"""JobBoard applications app: candidates and their applications."""
from django.contrib.auth import get_user_model
from django.db import models

User = get_user_model()


class Candidate(models.Model):
    """A person applying for jobs, with their CV and extracted profile."""

    user = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="candidate_profile",
        help_text="Linked account, when the candidate applied while logged in.",
    )
    full_name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    headline = models.CharField(
        max_length=200, blank=True, help_text="One line, e.g. Django Developer."
    )
    cv_text = models.TextField(
        blank=True, help_text="The CV as plain text (pasted or read from a file)."
    )
    cv_file = models.FileField(
        upload_to="cvs/", blank=True, null=True, help_text="The uploaded CV file."
    )
    skills = models.JSONField(
        default=list,
        blank=True,
        help_text="Skills from the built-in list, extracted from the CV.",
    )
    years_experience = models.FloatField(null=True, blank=True)
    degree_level = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["full_name"]

    def __str__(self):
        return self.full_name

    def extract_profile(self):
        """Fill skills, experience and degree from the CV text."""
        from apps.matching.extract import (
            extract_degree_level,
            extract_skills,
            extract_years_experience,
        )

        self.skills = extract_skills(self.cv_text)
        self.years_experience = extract_years_experience(self.cv_text)
        self.degree_level = extract_degree_level(self.cv_text)


class Application(models.Model):
    """One candidate's application for one job, with its match score."""

    class Status(models.TextChoices):
        APPLIED = "applied", "Applied"
        SHORTLISTED = "shortlisted", "Shortlisted"
        INTERVIEW = "interview", "Interview"
        HIRED = "hired", "Hired"
        REJECTED = "rejected", "Rejected"

    job = models.ForeignKey(
        "jobs.Job", on_delete=models.CASCADE, related_name="applications"
    )
    candidate = models.ForeignKey(
        Candidate, on_delete=models.CASCADE, related_name="applications"
    )
    cover_note = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.APPLIED
    )
    match_score = models.FloatField(
        null=True, blank=True, help_text="0–100 score against this job."
    )
    matched_skills = models.JSONField(default=list, blank=True)
    missing_skills = models.JSONField(default=list, blank=True)
    breakdown = models.JSONField(
        default=dict,
        blank=True,
        help_text="Where the score comes from: text, skills, "
        "experience and education points.",
    )
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-applied_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["job", "candidate"], name="unique_application_per_job"
            )
        ]

    def __str__(self):
        return f"{self.candidate.full_name} → {self.job.title}"

    def score_against_job(self):
        """Score this application against its job and store the result.

        Uses the vendored matching engine (TF-IDF + cosine similarity,
        skill match, experience and education fit). The score is stored
        on the application so ranking is a plain database sort.
        """
        from apps.matching.score import match_score

        result = match_score(self.candidate, self.job)
        self.match_score = result["score"]
        self.matched_skills = result["matched_skills"]
        self.missing_skills = result["missing_skills"]
        self.breakdown = result["breakdown"]
        return result
