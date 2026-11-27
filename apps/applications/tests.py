"""Tests for the JobBoard applications models."""
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase

from apps.applications.models import Application, Candidate
from apps.jobs.models import Company, Job

User = get_user_model()

AYESHA_CV = (
    "Ayesha Khan\n"
    "Python Developer\n"
    "5 years of experience building web applications with Python and Django.\n"
    "Skills: Python, Django, REST API, SQL, Git, Docker.\n"
    "Education: BS Computer Science, 2019."
)


class CandidateModelTests(TestCase):
    def test_str_returns_full_name(self):
        candidate = Candidate(full_name="Ayesha Khan", email="a@example.com")
        self.assertEqual(str(candidate), "Ayesha Khan")

    def test_extract_profile_fills_skills_experience_and_degree(self):
        candidate = Candidate.objects.create(
            full_name="Ayesha Khan", email="a@example.com", cv_text=AYESHA_CV
        )
        candidate.extract_profile()
        candidate.save()
        self.assertEqual(
            candidate.skills, ["Python", "SQL", "Django", "Git", "Docker", "REST API"]
        )
        self.assertEqual(candidate.years_experience, 5.0)
        self.assertEqual(candidate.degree_level, "Bachelor's")

    def test_extract_profile_handles_an_empty_cv(self):
        candidate = Candidate.objects.create(
            full_name="No CV", email="n@example.com", cv_text=""
        )
        candidate.extract_profile()
        self.assertEqual(candidate.skills, [])
        self.assertIsNone(candidate.years_experience)
        self.assertEqual(candidate.degree_level, "")


class ApplicationModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("employer", "e@example.com", "pw")
        self.company = Company.objects.create(
            name="Lahore Tech Solutions", location="Lahore", owner=self.user
        )
        self.job = Job.objects.create(
            company=self.company,
            title="Python Django Developer",
            description="We need a Python developer with Django, REST API, SQL and Git.",
            location="Lahore",
            min_experience_years=3,
            min_education="Bachelor's",
            posted_by=self.user,
        )
        self.job.refresh_required_skills()
        self.job.save()
        self.candidate = Candidate.objects.create(
            full_name="Ayesha Khan", email="a@example.com", cv_text=AYESHA_CV
        )
        self.candidate.extract_profile()
        self.candidate.save()

    def test_str_shows_candidate_and_job(self):
        application = Application.objects.create(job=self.job, candidate=self.candidate)
        self.assertEqual(str(application), "Ayesha Khan → Python Django Developer")

    def test_default_status_is_applied(self):
        application = Application.objects.create(job=self.job, candidate=self.candidate)
        self.assertEqual(application.status, Application.Status.APPLIED)

    def test_one_application_per_candidate_per_job(self):
        Application.objects.create(job=self.job, candidate=self.candidate)
        with self.assertRaises(IntegrityError):
            Application.objects.create(job=self.job, candidate=self.candidate)

    def test_score_against_job_stores_the_score_and_breakdown(self):
        application = Application.objects.create(job=self.job, candidate=self.candidate)
        result = application.score_against_job()
        application.save()
        self.assertGreaterEqual(application.match_score, 60)
        self.assertEqual(application.matched_skills, ["Python", "SQL", "Django", "Git", "REST API"])
        self.assertEqual(application.missing_skills, [])
        self.assertEqual(
            set(application.breakdown.keys()),
            {"text similarity", "skill match", "experience fit", "education fit", "total"},
        )
        self.assertEqual(result["score"], application.match_score)
