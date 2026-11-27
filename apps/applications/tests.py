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

"""Tests for the application flow: applying, dashboards and status changes."""
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from apps.applications.models import Application, Candidate
from apps.jobs.models import Job

User = get_user_model()

BILAL_CV = (
    "Bilal Ahmed\n"
    "Python Developer\n"
    "3 years of experience in Python and Django web development.\n"
    "Skills: Python, Django, Flask, JavaScript, SQL, Git.\n"
    "Education: BS Software Engineering, 2022."
)


class ApplyFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)

    def setUp(self):
        self.job = Job.objects.get(title="Python Django Developer")
        self.user = User.objects.create_user("newbie", "newbie@example.com", "pw")

    def test_apply_page_loads(self):
        response = self.client.get(reverse("applications:apply", args=[self.job.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Apply for Python Django Developer")

    def test_apply_with_pasted_cv_creates_a_scored_application(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("applications:apply", args=[self.job.pk]),
            {
                "full_name": "Bilal Ahmed",
                "email": "bilal.new@example.com",
                "phone": "",
                "headline": "Python Developer",
                "cv_text": BILAL_CV,
                "cover_note": "Keen to join.",
            },
        )
        self.assertRedirects(response, reverse("applications:candidate-dashboard"))
        application = Application.objects.get(job=self.job, candidate__email="bilal.new@example.com")
        self.assertGreaterEqual(application.match_score, 50)
        self.assertEqual(application.status, Application.Status.APPLIED)
        self.assertEqual(application.cover_note, "Keen to join.")
        # The candidate is told the application arrived.
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Application received", mail.outbox[0].subject)

    def test_applying_twice_for_the_same_job_is_blocked(self):
        self.client.force_login(self.user)
        url = reverse("applications:apply", args=[self.job.pk])
        data = {
            "full_name": "Bilal Ahmed",
            "email": "bilal.new@example.com",
            "cv_text": BILAL_CV,
        }
        self.client.post(url, data)
        self.client.post(url, data)
        self.assertEqual(
            Application.objects.filter(job=self.job, candidate__email="bilal.new@example.com").count(),
            1,
        )

    def test_apply_with_an_uploaded_text_cv(self):
        self.client.force_login(self.user)
        uploaded = SimpleUploadedFile("cv.txt", BILAL_CV.encode(), content_type="text/plain")
        response = self.client.post(
            reverse("applications:apply", args=[self.job.pk]),
            {"email": "bilal.new@example.com", "cv_file": uploaded},
        )
        self.assertRedirects(response, reverse("applications:candidate-dashboard"))
        candidate = Candidate.objects.get(email="bilal.new@example.com")
        self.assertEqual(candidate.full_name, "Bilal Ahmed")
        self.assertIn("Django", candidate.skills)

    def test_apply_without_a_cv_is_rejected(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("applications:apply", args=[self.job.pk]),
            {"full_name": "Nobody", "email": "nobody@example.com", "cv_text": ""},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Application.objects.filter(candidate__email="nobody@example.com").exists())

    def test_applying_without_an_account_works(self):
        response = self.client.post(
            reverse("applications:apply", args=[self.job.pk]),
            {
                "full_name": "Guest Applicant",
                "email": "guest@example.com",
                "cv_text": BILAL_CV,
            },
        )
        # The dashboard needs a login, so only the redirect itself is checked.
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("applications:candidate-dashboard"))
        candidate = Candidate.objects.get(email="guest@example.com")
        self.assertIsNone(candidate.user)

    def test_applying_to_a_closed_job_is_blocked(self):
        self.job.status = Job.Status.CLOSED
        self.job.save()
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("applications:apply", args=[self.job.pk]),
            {"full_name": "Bilal Ahmed", "email": "bilal.new@example.com", "cv_text": BILAL_CV},
        )
        self.assertRedirects(response, self.job.get_absolute_url())
        self.assertFalse(Application.objects.filter(candidate__email="bilal.new@example.com").exists())


class DashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)

    def test_employer_dashboard_ranks_applicants_best_first(self):
        self.client.force_login(User.objects.get(username="demo-employer"))
        response = self.client.get(reverse("applications:employer-dashboard"))
        self.assertEqual(response.status_code, 200)
        django_entry = next(
            entry
            for entry in response.context["ranked_jobs"]
            if entry["job"].title == "Python Django Developer"
        )
        self.assertEqual(
            [a.candidate.full_name for a in django_entry["applications"]],
            ["Ayesha Khan", "Bilal Ahmed", "Usman Tariq", "Omar Raza"],
        )
        self.assertContains(response, "69.9")

    def test_employer_dashboard_requires_login(self):
        response = self.client.get(reverse("applications:employer-dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)

    def test_candidate_dashboard_shows_applications_and_recommendations(self):
        self.client.force_login(User.objects.get(username="demo-candidate"))
        response = self.client.get(reverse("applications:candidate-dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Python Django Developer")
        self.assertContains(response, "Data Analyst")
        # Ayesha has not applied for the React job, so it is recommended.
        self.assertContains(response, "React Frontend Developer")

    def test_candidate_dashboard_without_a_profile_is_helpful(self):
        user = User.objects.create_user("fresh", "fresh@example.com", "pw")
        self.client.force_login(user)
        response = self.client.get(reverse("applications:candidate-dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No candidate profile yet")


class ApplicationDetailTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)

    def application(self):
        return Application.objects.get(
            job__title="Python Django Developer",
            candidate__full_name="Ayesha Khan",
        )

    def test_owner_can_review_an_application(self):
        self.client.force_login(User.objects.get(username="demo-employer"))
        response = self.client.get(
            reverse("applications:application-detail", args=[self.application().pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ayesha Khan")
        self.assertContains(response, "69.9")
        self.assertContains(response, "Change status")

    def test_applicant_can_review_their_own_application(self):
        self.client.force_login(User.objects.get(username="demo-candidate"))
        response = self.client.get(
            reverse("applications:application-detail", args=[self.application().pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Change status")

    def test_a_stranger_cannot_review_an_application(self):
        other = User.objects.create_user("other", "o@example.com", "pw")
        self.client.force_login(other)
        response = self.client.get(
            reverse("applications:application-detail", args=[self.application().pk])
        )
        self.assertRedirects(response, reverse("home"))

    def test_owner_can_change_the_status_and_the_candidate_is_emailed(self):
        self.client.force_login(User.objects.get(username="demo-employer"))
        application = self.application()
        response = self.client.post(
            reverse("applications:change-status", args=[application.pk]),
            {"status": "shortlisted"},
        )
        self.assertRedirects(
            response, reverse("applications:application-detail", args=[application.pk])
        )
        application.refresh_from_db()
        self.assertEqual(application.status, Application.Status.SHORTLISTED)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Shortlisted", mail.outbox[0].body)

    def test_someone_else_cannot_change_the_status(self):
        other = User.objects.create_user("other", "o@example.com", "pw")
        self.client.force_login(other)
        application = self.application()
        self.client.post(
            reverse("applications:change-status", args=[application.pk]),
            {"status": "hired"},
        )
        application.refresh_from_db()
        self.assertEqual(application.status, Application.Status.APPLIED)

    def test_status_change_by_get_does_nothing(self):
        self.client.force_login(User.objects.get(username="demo-employer"))
        application = self.application()
        self.client.get(reverse("applications:change-status", args=[application.pk]))
        application.refresh_from_db()
        self.assertEqual(application.status, Application.Status.APPLIED)
