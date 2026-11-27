"""JobBoard jobs app: companies and job postings."""
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone

User = get_user_model()


class Company(models.Model):
    """An employer that posts jobs."""

    class Industry(models.TextChoices):
        TECHNOLOGY = "technology", "Technology"
        FINANCE = "finance", "Finance"
        HEALTHCARE = "healthcare", "Healthcare"
        EDUCATION = "education", "Education"
        RETAIL = "retail", "Retail"
        MANUFACTURING = "manufacturing", "Manufacturing"
        MEDIA = "media", "Media"
        OTHER = "other", "Other"

    name = models.CharField(max_length=200)
    industry = models.CharField(
        max_length=20, choices=Industry.choices, default=Industry.TECHNOLOGY
    )
    location = models.CharField(max_length=200)
    website = models.URLField(blank=True)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="companies",
        help_text="The user who manages this company.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "companies"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Job(models.Model):
    """One open (or closed) job posting."""

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"

    class JobType(models.TextChoices):
        FULL_TIME = "full-time", "Full-time"
        PART_TIME = "part-time", "Part-time"
        CONTRACT = "contract", "Contract"
        INTERNSHIP = "internship", "Internship"

    class Education(models.TextChoices):
        NONE = "", "No minimum"
        MATRIC = "Matric", "Matric"
        INTERMEDIATE = "Intermediate", "Intermediate"
        DIPLOMA = "Diploma", "Diploma"
        BACHELORS = "Bachelor's", "Bachelor's"
        MASTERS = "Master's", "Master's"
        PHD = "PhD", "PhD"

    company = models.ForeignKey(
        Company, on_delete=models.CASCADE, related_name="jobs"
    )
    title = models.CharField(max_length=200)
    description = models.TextField(
        help_text="What the job involves. Required skills are pulled "
        "from this text when the job is saved."
    )
    location = models.CharField(max_length=200, help_text="City, or Remote.")
    job_type = models.CharField(
        max_length=20, choices=JobType.choices, default=JobType.FULL_TIME
    )
    salary_min = models.PositiveIntegerField(
        null=True, blank=True, help_text="Monthly salary in PKR (lowest)."
    )
    salary_max = models.PositiveIntegerField(
        null=True, blank=True, help_text="Monthly salary in PKR (highest)."
    )
    required_skills = models.JSONField(
        default=list,
        blank=True,
        help_text="Skills from the built-in list, extracted from the "
        "description when the job is saved.",
    )
    min_experience_years = models.PositiveSmallIntegerField(
        null=True, blank=True, help_text="Minimum years of experience, if any."
    )
    min_education = models.CharField(
        max_length=20, choices=Education.choices, default=Education.NONE, blank=True
    )
    deadline = models.DateField(
        null=True, blank=True, help_text="Last day to apply. Empty means no deadline."
    )
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.OPEN
    )
    posted_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="posted_jobs",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} at {self.company.name}"

    def get_absolute_url(self):
        return reverse("jobs:detail", args=[self.pk])

    def clean(self):
        """A salary range must make sense: max cannot be below min."""
        super().clean()
        if (
            self.salary_min is not None
            and self.salary_max is not None
            and self.salary_max < self.salary_min
        ):
            raise ValidationError(
                {"salary_max": "Maximum salary cannot be below minimum salary."}
            )

    @property
    def is_open(self):
        """Open and, when a deadline is set, not past it."""
        if self.status != self.Status.OPEN:
            return False
        if self.deadline and self.deadline < timezone.localdate():
            return False
        return True

    @property
    def search_text(self):
        """One string the list view searches: title, company, place, skills."""
        parts = [self.title, self.description, self.company.name, self.location]
        parts.extend(self.required_skills)
        return " ".join(parts)

    @property
    def salary_display(self):
        """Human-readable salary range, or an empty string."""
        if self.salary_min and self.salary_max:
            return f"PKR {self.salary_min:,} – {self.salary_max:,}"
        if self.salary_min:
            return f"PKR {self.salary_min:,}+"
        if self.salary_max:
            return f"Up to PKR {self.salary_max:,}"
        return ""

    def refresh_required_skills(self):
        """Extract the required skills from the description text."""
        from apps.matching.extract import extract_skills

        self.required_skills = extract_skills(self.description)
