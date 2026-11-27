"""Recompute the match score of every application.

Run this after changing the matching code, so stored scores and
rankings reflect the current scorer instead of an older one.
"""
from django.core.management.base import BaseCommand

from apps.applications.models import Application


class Command(BaseCommand):
    help = "Recompute the match score of every application."

    def handle(self, *args, **options):
        count = 0
        for application in Application.objects.select_related("job", "candidate"):
            application.score_against_job()
            application.save(update_fields=[
                "match_score", "matched_skills", "missing_skills", "breakdown"
            ])
            count += 1
        self.stdout.write(self.style.SUCCESS(f"Rescored {count} applications."))
