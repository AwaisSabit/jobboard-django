"""Read CVs from files and uploads.

Supported formats: text files, PDF and Word. Each reader returns
plain text. Uploaded files (from a Django form) are read from memory,
so no temporary file is needed.
"""

from io import BytesIO
from pathlib import Path

SUPPORTED_SUFFIXES = {".txt", ".pdf", ".docx"}


def read_text_file(path):
    """Read a plain-text CV file and return its text."""
    return Path(path).read_text(encoding="utf-8", errors="replace")


def read_pdf_file(path):
    """Read a PDF CV and return its text, page by page.

    Scanned PDFs (pictures of text) have no extractable text, so they
    come back empty — the README says so plainly.
    """
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")
    return "\n".join(pages).strip()


def read_word_file(path):
    """Read a Word (.docx) CV and return its text, paragraph by paragraph."""
    from docx import Document

    document = Document(str(path))
    parts = [p.text for p in document.paragraphs if p.text.strip()]
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    parts.append(cell.text)
    return "\n".join(parts).strip()


def read_pdf_bytes(data):
    """Read a PDF from bytes (an uploaded file) and return its text."""
    from pypdf import PdfReader

    reader = PdfReader(BytesIO(data))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages).strip()


def read_word_bytes(data):
    """Read a Word file from bytes (an uploaded file) and return its text."""
    from docx import Document

    document = Document(BytesIO(data))
    parts = [p.text for p in document.paragraphs if p.text.strip()]
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    parts.append(cell.text)
    return "\n".join(parts).strip()


def read_cv_upload(uploaded_file):
    """Read a CV from a Django uploaded file and return its text.

    The file type comes from the file name. Raises ValueError for
    anything outside .txt, .pdf and .docx.
    """
    suffix = Path(uploaded_file.name).suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError(f"Unsupported CV file type: {suffix or '(no extension)'}")
    if suffix == ".txt":
        return uploaded_file.read().decode("utf-8", errors="replace")
    data = uploaded_file.read()
    if suffix == ".pdf":
        return read_pdf_bytes(data)
    return read_word_bytes(data)


def guess_name(text, source):
    """Guess the candidate's name from the first non-empty line.

    Falls back to the file name (without extension) when the text is
    empty or the first line looks like a heading.
    """
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.lower() in {"curriculum vitae", "cv", "resume"}:
            continue
        words = line.split()
        if 1 <= len(words) <= 4 and all(w[0].isupper() for w in words if w):
            return line
        return line
    return Path(source).stem.replace("_", " ").replace("-", " ").title()


def parse_cv_file(path):
    """Parse a CV file into a (name, text) pair.

    Supports .txt, .pdf and .docx files.
    """
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".txt":
        text = read_text_file(path)
    elif suffix == ".pdf":
        text = read_pdf_file(path)
    elif suffix == ".docx":
        text = read_word_file(path)
    else:
        raise ValueError(f"Unsupported CV file type: {suffix or '(no extension)'}")
    return guess_name(text, str(path)), text
