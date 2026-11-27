"""JobBoard applications app forms: applying for a job."""
from django import forms

from apps.matching.parse import SUPPORTED_SUFFIXES, guess_name, read_cv_upload


class ApplyForm(forms.Form):
    """Apply for a job with a pasted CV, an uploaded CV, or both.

    At least one of ``cv_text`` and ``cv_file`` is required. When a
    file is uploaded its text is read here, so the view works with
    one plain-text CV either way.
    """

    full_name = forms.CharField(
        max_length=200, required=False, help_text="Left blank, it is guessed from your CV."
    )
    email = forms.EmailField()
    phone = forms.CharField(max_length=30, required=False)
    headline = forms.CharField(
        max_length=200, required=False, help_text="One line, e.g. Django Developer."
    )
    cv_text = forms.CharField(
        widget=forms.Textarea(
            attrs={"placeholder": "Paste your CV here, or upload a file below."}
        ),
        required=False,
    )
    cv_file = forms.FileField(
        required=False,
        help_text=f"Optional. Accepted: {', '.join(sorted(SUPPORTED_SUFFIXES))}. "
        "Scanned PDFs (pictures of text) read as empty.",
    )
    cover_note = forms.CharField(
        widget=forms.Textarea(attrs={"placeholder": "A short note to the employer (optional)."}),
        required=False,
    )

    def clean(self):
        """Require a CV in one form or the other, and read the file."""
        cleaned = super().clean()
        cv_text = (cleaned.get("cv_text") or "").strip()
        uploaded = cleaned.get("cv_file")
        file_text = ""
        if uploaded:
            try:
                file_text = read_cv_upload(uploaded).strip()
            except ValueError as exc:
                self.add_error("cv_file", str(exc))
            except Exception:
                self.add_error("cv_file", "That file could not be read. Try a .txt, .pdf or .docx CV.")
        if not cv_text and not file_text:
            raise forms.ValidationError(
                "Add your CV — paste the text, upload a file, or both."
            )
        # The pasted text wins when both are given; the file is the fallback.
        cleaned["cv_text"] = cv_text or file_text
        if not cleaned.get("full_name"):
            cleaned["full_name"] = guess_name(cleaned["cv_text"], "candidate")
        return cleaned


class StatusForm(forms.Form):
    """Change an application's status (employer only)."""

    status = forms.ChoiceField(choices=[])
    note = forms.CharField(required=False, widget=forms.HiddenInput)

    def __init__(self, *args, application=None, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.applications.models import Application

        self.fields["status"].choices = Application.Status.choices
        if application is not None:
            self.fields["status"].initial = application.status
