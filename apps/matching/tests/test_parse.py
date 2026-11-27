"""Tests for CV parsing: text, PDF and Word files and uploads."""
from io import BytesIO
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from docx import Document

from apps.matching.parse import (
    guess_name,
    parse_cv_file,
    read_cv_upload,
    read_pdf_file,
    read_text_file,
    read_word_file,
)

CV_TEXT = (
    "Ayesha Khan\n"
    "Python Developer\n"
    "5 years of experience with Python and Django.\n"
)


def make_pdf_bytes(line):
    """Build a minimal one-page PDF holding one line of text.

    Offsets for the cross-reference table are computed from the real
    byte positions, so pypdf reads it like any normal PDF.
    """
    stream = f"BT /F1 24 Tf 100 700 Td ({line}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    out = [b"%PDF-1.4\n"]
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(sum(len(part) for part in out))
        out.append(f"{number} 0 obj\n".encode() + body + b"\nendobj\n")
    xref_at = sum(len(part) for part in out)
    xref = [f"xref\n0 {len(objects) + 1}\n".encode()]
    xref.append(b"0000000000 65535 f \n")
    for offset in offsets:
        xref.append(f"{offset:010d} 00000 n \n".encode())
    out.extend(xref)
    out.append(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_at}\n%%EOF\n".encode()
    )
    return b"".join(out)


def make_docx_bytes(text):
    """Build a .docx file in memory holding the given lines."""
    document = Document()
    for line in text.splitlines():
        document.add_paragraph(line)
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


class ParseFileTests(SimpleTestCase):
    def test_read_text_file(self):
        with self.subTest("text file round-trips"):
            path = Path("/tmp/jobboard-test-cv.txt")
            path.write_text(CV_TEXT, encoding="utf-8")
            try:
                self.assertEqual(read_text_file(path), CV_TEXT)
            finally:
                path.unlink()

    def test_read_word_file(self):
        path = Path("/tmp/jobboard-test-cv.docx")
        path.write_bytes(make_docx_bytes(CV_TEXT))
        try:
            self.assertIn("Ayesha Khan", read_word_file(path))
            self.assertIn("Python and Django", read_word_file(path))
        finally:
            path.unlink()

    def test_read_pdf_file(self):
        path = Path("/tmp/jobboard-test-cv.pdf")
        path.write_bytes(make_pdf_bytes("Ayesha Khan"))
        try:
            self.assertIn("Ayesha Khan", read_pdf_file(path))
        finally:
            path.unlink()

    def test_parse_cv_file_returns_name_and_text(self):
        path = Path("/tmp/jobboard-test-cv.txt")
        path.write_text(CV_TEXT, encoding="utf-8")
        try:
            name, text = parse_cv_file(path)
            self.assertEqual(name, "Ayesha Khan")
            self.assertIn("Python and Django", text)
        finally:
            path.unlink()

    def test_parse_cv_file_rejects_unknown_types(self):
        with self.assertRaises(ValueError):
            parse_cv_file("/tmp/jobboard-test-cv.exe")


class ReadUploadTests(SimpleTestCase):
    def test_text_upload(self):
        uploaded = SimpleUploadedFile("cv.txt", CV_TEXT.encode(), content_type="text/plain")
        self.assertIn("Ayesha Khan", read_cv_upload(uploaded))

    def test_word_upload(self):
        uploaded = SimpleUploadedFile(
            "cv.docx",
            make_docx_bytes(CV_TEXT),
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        self.assertIn("Ayesha Khan", read_cv_upload(uploaded))

    def test_pdf_upload(self):
        uploaded = SimpleUploadedFile(
            "cv.pdf", make_pdf_bytes("Ayesha Khan"), content_type="application/pdf"
        )
        self.assertIn("Ayesha Khan", read_cv_upload(uploaded))

    def test_unsupported_upload_is_rejected(self):
        uploaded = SimpleUploadedFile("cv.exe", b"junk", content_type="application/octet-stream")
        with self.assertRaises(ValueError):
            read_cv_upload(uploaded)


class GuessNameTests(SimpleTestCase):
    def test_first_line_is_the_name(self):
        self.assertEqual(guess_name(CV_TEXT, "cv.txt"), "Ayesha Khan")

    def test_cv_heading_is_skipped(self):
        self.assertEqual(
            guess_name("Curriculum Vitae\nBilal Ahmed\nPython.", "cv.txt"),
            "Bilal Ahmed",
        )

    def test_empty_text_falls_back_to_the_file_name(self):
        self.assertEqual(guess_name("", "my_cv_file.txt"), "My Cv File")
