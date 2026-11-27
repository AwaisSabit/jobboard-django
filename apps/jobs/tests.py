"""Tests for the JobBoard jobs models."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from apps.jobs.models import Company, Job

User = get_user_model()


class CompanyModelTests(TestCase):
    def test_str_returns_name(self):
        company = Company(name="Lahore Tech Solutions", location="Lahore")
        self.assertEqual(str(company), "Lahore Tech Solutions")

    def test_default_industry_is_technology(self):
        company = Company.objects.create(name="Acme", location="Lahore")
        self.assertEqual(company.industry, Company.Industry.TECHNOLOGY)


class JobModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("employer", "e@example.com", "pw")
        self.company = Company.objects.create(
            name="Lahore Tech Solutions", location="Lahore", owner=self.user
        )
        self.job = Job.objects.create(
            company=self.company,
            title="Python Django Developer",
            description="Python and Django work with REST APIs, SQL and Git.",
            location="Lahore",
            salary_min=150000,
            salary_max=250000,
            min_experience_years=3,
            min_education="Bachelor's",
            posted_by=self.user,
        )

    def test_str_shows_title_and_company(self):
        self.assertEqual(str(self.job), "Python Django Developer at Lahore Tech Solutions")

    def test_salary_range_must_make_sense(self):
        self.job.salary_max = 100000
        with self.assertRaises(ValidationError):
            self.job.full_clean()

    def test_equal_salaries_are_allowed(self):
        self.job.salary_max = 150000
        self.job.full_clean()

    def test_no_salary_is_allowed(self):
        self.job.salary_min = None
        self.job.salary_max = None
        self.job.full_clean()

    def test_is_open_when_open_with_no_deadline(self):
        self.assertTrue(self.job.is_open)

    def test_is_open_is_false_when_closed(self):
        self.job.status = Job.Status.CLOSED
        self.job.save()
        self.assertFalse(self.job.is_open)

    def test_is_open_is_false_after_the_deadline(self):
        self.job.deadline = timezone.localdate() - timedelta(days=1)
        self.job.save()
        self.assertFalse(self.job.is_open)

    def test_is_open_is_true_on_the_deadline_day(self):
        self.job.deadline = timezone.localdate()
        self.job.save()
        self.assertTrue(self.job.is_open)

    def test_salary_display_with_a_range(self):
        self.assertEqual(self.job.salary_display, "PKR 150,000 – 250,000")

    def test_salary_display_with_minimum_only(self):
        self.job.salary_max = None
        self.assertEqual(self.job.salary_display, "PKR 150,000+")

    def test_salary_display_with_maximum_only(self):
        self.job.salary_min = None
        self.assertEqual(self.job.salary_display, "Up to PKR 250,000")

    def test_salary_display_is_empty_with_no_salary(self):
        self.job.salary_min = None
        self.job.salary_max = None
        self.assertEqual(self.job.salary_display, "")

    def test_search_text_covers_title_company_place_and_skills(self):
        self.job.required_skills = ["Python", "Django"]
        text = self.job.search_text
        self.assertIn("Python Django Developer", text)
        self.assertIn("Lahore Tech Solutions", text)
        self.assertIn("Lahore", text)
        self.assertIn("Django", text)

    def test_refresh_required_skills_reads_the_description(self):
        self.job.refresh_required_skills()
        self.assertEqual(
            self.job.required_skills, ["Python", "SQL", "Django", "Git", "REST API"]
        )

    def test_get_absolute_url_points_at_the_detail_page(self):
        self.assertEqual(self.job.get_absolute_url(), f"/jobs/{self.job.pk}/")

    def test_newest_jobs_come_first(self):
        newer = Job.objects.create(
            company=self.company,
            title="React Frontend Developer",
            description="React work.",
            location="Karachi",
        )
        self.assertEqual(list(Job.objects.all()), [newer, self.job])
