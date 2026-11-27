"""JobBoard applications admin: candidates and their applications."""
from django.contrib import admin

from apps.applications.models import Application, Candidate


@admin.register(Candidate)
class CandidateAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "email",
        "headline",
        "years_experience",
        "degree_level",
        "created_at",
    )
    search_fields = ("full_name", "email", "headline")
    readonly_fields = ("created_at",)


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = (
        "candidate",
        "job",
        "match_score",
        "status",
        "applied_at",
    )
    list_filter = ("status", "job")
    search_fields = ("candidate__full_name", "candidate__email", "job__title")
    readonly_fields = (
        "match_score",
        "matched_skills",
        "missing_skills",
        "breakdown",
        "applied_at",
        "updated_at",
    )
    actions = ["rescore_applications"]

    @admin.action(description="Rescore the selected applications")
    def rescore_applications(self, request, queryset):
        for application in queryset:
            application.score_against_job()
            application.save(update_fields=[
                "match_score", "matched_skills", "missing_skills", "breakdown"
            ])
        self.message_user(request, f"Rescored {queryset.count()} application(s).")
