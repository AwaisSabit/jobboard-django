"""JobBoard jobs app forms: posting and editing jobs and companies."""
from django import forms
from django.utils import timezone

from apps.jobs.models import Company, Job


class CompanyForm(forms.ModelForm):
    """Create a company an employer can post jobs under."""

    class Meta:
        model = Company
        fields = ["name", "industry", "location", "website", "description"]


class JobForm(forms.ModelForm):
    """Post or edit a job.

    The company list is limited to companies the user owns, so one
    employer cannot post under another employer's name. The required
    skills are extracted from the description when the job is saved.
    """

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields["company"].queryset = Company.objects.filter(owner=user)
        self.fields["deadline"].widget = forms.DateInput(attrs={"type": "date"})

    class Meta:
        model = Job
        fields = [
            "company",
            "title",
            "description",
            "location",
            "job_type",
            "salary_min",
            "salary_max",
            "min_experience_years",
            "min_education",
            "deadline",
        ]
        widgets = {
            "description": forms.Textarea(
                attrs={
                    "placeholder": "What the job involves, and the skills it "
                    "needs — the required skills are pulled from this text."
                }
            ),
        }

    def clean_deadline(self):
        """A deadline in the past would close the job before it opens."""
        deadline = self.cleaned_data.get("deadline")
        if deadline and deadline < timezone.localdate():
            raise forms.ValidationError("The deadline cannot be in the past.")
        return deadline
