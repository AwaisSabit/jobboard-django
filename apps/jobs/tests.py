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

"""Tests for the job views: list, detail, posting, editing and closing."""
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from apps.jobs.models import Company, Job

User = get_user_model()


class HomeViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)

    def test_home_page_loads_with_open_jobs(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        # The home page shows the six newest jobs; the Django job is older.
        self.assertContains(response, "Machine Learning Engineer")
        self.assertContains(response, "8 open jobs")

    def test_health_check_returns_ok(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})


class JobListViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)

    def test_list_shows_open_jobs(self):
        response = self.client.get(reverse("jobs:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Python Django Developer")
        self.assertContains(response, "React Frontend Developer")

    def test_search_by_keyword(self):
        response = self.client.get(reverse("jobs:list"), {"q": "django"})
        self.assertContains(response, "Python Django Developer")
        self.assertNotContains(response, "React Frontend Developer")

    def test_search_by_company(self):
        response = self.client.get(reverse("jobs:list"), {"q": "Islamabad Data Labs"})
        self.assertContains(response, "Data Analyst")
        self.assertContains(response, "Machine Learning Engineer")
        self.assertNotContains(response, "Python Django Developer")

    def test_filter_by_location(self):
        response = self.client.get(reverse("jobs:list"), {"location": "Karachi"})
        self.assertContains(response, "React Frontend Developer")
        self.assertContains(response, "DevOps Engineer")
        self.assertNotContains(response, "Python Django Developer")

    def test_filter_by_job_type(self):
        response = self.client.get(reverse("jobs:list"), {"job_type": "contract"})
        self.assertContains(response, "Flutter Mobile Developer")
        self.assertNotContains(response, "Python Django Developer")

    def test_filter_by_minimum_salary(self):
        response = self.client.get(reverse("jobs:list"), {"salary_min": "190000"})
        # Only jobs whose top salary reaches 190,000 stay.
        self.assertContains(response, "Python Django Developer")
        self.assertContains(response, "Machine Learning Engineer")
        self.assertNotContains(response, "Digital Marketing Executive")

    def test_sort_by_highest_salary(self):
        response = self.client.get(reverse("jobs:list"), {"sort": "salary"})
        titles = [job.title for job in response.context["jobs"]]
        self.assertEqual(titles[0], "Machine Learning Engineer")

    def test_pagination_splits_many_jobs(self):
        company = Company.objects.get(name="Lahore Tech Solutions")
        for number in range(5):
            Job.objects.create(
                company=company,
                title=f"Extra Job {number}",
                description="Extra work.",
                location="Lahore",
            )
        page_1 = self.client.get(reverse("jobs:list"))
        self.assertTrue(page_1.context["page_obj"].has_next())
        self.assertEqual(len(page_1.context["jobs"]), 10)
        page_2 = self.client.get(reverse("jobs:list"), {"page": 2})
        self.assertEqual(len(page_2.context["jobs"]), 3)

    def test_no_results_message(self):
        response = self.client.get(reverse("jobs:list"), {"q": "astronaut"})
        self.assertContains(response, "No open jobs match those filters")


class JobDetailViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)

    def test_detail_shows_skills_and_salary(self):
        job = Job.objects.get(title="Python Django Developer")
        response = self.client.get(job.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Python")
        self.assertContains(response, "PKR 150,000")
        self.assertContains(response, "Lahore Tech Solutions")

    def test_closed_job_says_so(self):
        job = Job.objects.get(title="Python Django Developer")
        job.status = Job.Status.CLOSED
        job.save()
        response = self.client.get(job.get_absolute_url())
        self.assertContains(response, "closed to applications")

    def test_missing_job_is_404(self):
        response = self.client.get("/jobs/9999/")
        self.assertEqual(response.status_code, 404)


class JobCreateViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)

    def test_posting_requires_login(self):
        response = self.client.get(reverse("jobs:create"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)

    def test_owner_can_post_a_job_and_skills_are_extracted(self):
        self.client.force_login(User.objects.get(username="demo-employer"))
        company = Company.objects.get(name="Lahore Tech Solutions")
        response = self.client.post(
            reverse("jobs:create"),
            {
                "company": company.pk,
                "title": "Junior Python Developer",
                "description": "Python and Django work with Git.",
                "location": "Lahore",
                "job_type": "full-time",
                "salary_min": 90000,
                "salary_max": 130000,
                "min_experience_years": 0,
                "min_education": "",
                "deadline": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        job = Job.objects.get(title="Junior Python Developer")
        self.assertEqual(job.posted_by.username, "demo-employer")
        self.assertEqual(job.required_skills, ["Python", "Django", "Git"])

    def test_salary_range_is_validated(self):
        self.client.force_login(User.objects.get(username="demo-employer"))
        company = Company.objects.get(name="Lahore Tech Solutions")
        response = self.client.post(
            reverse("jobs:create"),
            {
                "company": company.pk,
                "title": "Bad Salary Job",
                "description": "Python work.",
                "location": "Lahore",
                "job_type": "full-time",
                "salary_min": 200000,
                "salary_max": 100000,
                "min_experience_years": "",
                "min_education": "",
                "deadline": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFormError(response.context["form"], "salary_max", "Maximum salary cannot be below minimum salary.")
        self.assertFalse(Job.objects.filter(title="Bad Salary Job").exists())

    def test_past_deadline_is_rejected(self):
        self.client.force_login(User.objects.get(username="demo-employer"))
        company = Company.objects.get(name="Lahore Tech Solutions")
        response = self.client.post(
            reverse("jobs:create"),
            {
                "company": company.pk,
                "title": "Late Job",
                "description": "Python work.",
                "location": "Lahore",
                "job_type": "full-time",
                "salary_min": "",
                "salary_max": "",
                "min_experience_years": "",
                "min_education": "",
                "deadline": "2020-01-01",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFormError(response.context["form"], "deadline", "The deadline cannot be in the past.")


class JobEditAndCloseTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)

    def test_owner_can_edit_the_job(self):
        self.client.force_login(User.objects.get(username="demo-employer"))
        job = Job.objects.get(title="Python Django Developer")
        response = self.client.post(
            reverse("jobs:edit", args=[job.pk]),
            {
                "company": job.company.pk,
                "title": "Senior Python Django Developer",
                "description": job.description,
                "location": job.location,
                "job_type": job.job_type,
                "salary_min": job.salary_min,
                "salary_max": job.salary_max,
                "min_experience_years": job.min_experience_years,
                "min_education": job.min_education,
                "deadline": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        job.refresh_from_db()
        self.assertEqual(job.title, "Senior Python Django Developer")

    def test_someone_else_cannot_edit_the_job(self):
        other = User.objects.create_user("other", "o@example.com", "pw")
        self.client.force_login(other)
        job = Job.objects.get(title="Python Django Developer")
        response = self.client.get(reverse("jobs:edit", args=[job.pk]))
        self.assertEqual(response.status_code, 403)

    def test_owner_can_close_the_job(self):
        self.client.force_login(User.objects.get(username="demo-employer"))
        job = Job.objects.get(title="Python Django Developer")
        response = self.client.post(reverse("jobs:close", args=[job.pk]))
        self.assertEqual(response.status_code, 302)
        job.refresh_from_db()
        self.assertEqual(job.status, Job.Status.CLOSED)

    def test_someone_else_cannot_close_the_job(self):
        other = User.objects.create_user("other", "o@example.com", "pw")
        self.client.force_login(other)
        job = Job.objects.get(title="Python Django Developer")
        self.client.post(reverse("jobs:close", args=[job.pk]))
        job.refresh_from_db()
        self.assertEqual(job.status, Job.Status.OPEN)


class CompanyCreateTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)

    def test_creating_a_company_leads_to_posting_a_job(self):
        self.client.force_login(User.objects.get(username="demo-employer"))
        response = self.client.post(
            reverse("jobs:company-create"),
            {
                "name": "New Startup",
                "industry": "technology",
                "location": "Lahore",
                "website": "",
                "description": "Brand new.",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("jobs:create"))
        company = Company.objects.get(name="New Startup")
        self.assertEqual(company.owner.username, "demo-employer")
