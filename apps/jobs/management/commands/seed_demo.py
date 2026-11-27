"""Seed the demo data: fictional companies, jobs, candidates and applications.

Running it twice resets the demo: companies, jobs, candidates and
applications are deleted and recreated, and the demo users are
recreated. Real accounts (anything not in DEMO_USERS) are untouched.

Demo accounts (dev only — the passwords are in the README):
  demo-employer / DemoPass123!  — posts jobs for two companies
  demo-candidate / DemoPass123! — Ayesha Khan's candidate profile
  admin / AdminPass123!         — superuser
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from apps.applications.models import Application, Candidate
from apps.jobs.demo_data import APPLICATIONS, CANDIDATES, COMPANIES, DEMO_USERS, JOBS
from apps.jobs.models import Company, Job
from apps.matching.rank import rank_applications

User = get_user_model()

EMPLOYER_COMPANIES = next(
    demo["companies"] for demo in DEMO_USERS if demo["username"] == "demo-employer"
)


class Command(BaseCommand):
    help = "Seed fictional demo companies, jobs, candidates and applications."

    def handle(self, *args, **options):
        Application.objects.all().delete()
        Candidate.objects.all().delete()
        Job.objects.all().delete()
        Company.objects.all().delete()
        for demo in DEMO_USERS:
            User.objects.filter(username=demo["username"]).delete()

        users = {}
        for demo in DEMO_USERS:
            user = User.objects.create_user(
                username=demo["username"],
                email=demo["email"],
                password=demo["password"],
            )
            user.is_staff = demo.get("is_staff", False)
            user.is_superuser = demo.get("is_superuser", False)
            user.save()
            users[demo["username"]] = user
        employer = users["demo-employer"]

        companies = {}
        for data in COMPANIES:
            company = Company.objects.create(
                name=data["name"],
                industry=data["industry"],
                location=data["location"],
                website=data["website"],
                description=data["description"],
                owner=employer if data["name"] in EMPLOYER_COMPANIES else None,
            )
            companies[data["name"]] = company

        jobs = {}
        for data in JOBS:
            job = Job.objects.create(
                company=companies[data["company"]],
                title=data["title"],
                description=data["description"],
                location=data["location"],
                job_type=data["job_type"],
                salary_min=data["salary_min"],
                salary_max=data["salary_max"],
                min_experience_years=data["min_experience_years"],
                min_education=data["min_education"],
                posted_by=employer,
            )
            job.refresh_required_skills()
            job.save(update_fields=["required_skills"])
            jobs[data["title"]] = job

        candidates = {}
        for data in CANDIDATES:
            candidate = Candidate.objects.create(
                full_name=data["full_name"],
                email=data["email"],
                phone=data["phone"],
                headline=data["headline"],
                cv_text=data["cv_text"],
            )
            candidate.extract_profile()
            candidate.save()
            candidates[data["full_name"]] = candidate
        candidates["Ayesha Khan"].user = users["demo-candidate"]
        candidates["Ayesha Khan"].save(update_fields=["user"])

        total = 0
        for name, titles in APPLICATIONS.items():
            for title in titles:
                application = Application.objects.create(
                    job=jobs[title], candidate=candidates[name]
                )
                application.score_against_job()
                application.save(update_fields=[
                    "match_score", "matched_skills", "missing_skills", "breakdown"
                ])
                total += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {Company.objects.count()} companies, "
                f"{Job.objects.count()} jobs, "
                f"{Candidate.objects.count()} candidates and "
                f"{total} applications."
            )
        )
        flagship = jobs["Python Django Developer"]
        self.stdout.write("Ranked applicants for Python Django Developer:")
        for application in rank_applications(flagship):
            self.stdout.write(
                f"  {application.match_score:>5}/100  "
                f"{application.candidate.full_name}"
            )
        self.stdout.write(
            "Demo accounts: demo-employer / DemoPass123!, "
            "demo-candidate / DemoPass123!, admin / AdminPass123!"
        )
