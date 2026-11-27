"""JobBoard jobs admin: companies and job postings."""
from django.contrib import admin

from apps.jobs.models import Company, Job

admin.site.site_header = "JobBoard admin"
admin.site.site_title = "JobBoard admin"
admin.site.index_title = "JobBoard"


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "industry", "location", "owner", "created_at")
    list_filter = ("industry",)
    search_fields = ("name", "location")
    ordering = ("name",)


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "company",
        "location",
        "job_type",
        "status",
        "salary_min",
        "salary_max",
        "created_at",
    )
    list_filter = ("status", "job_type", "company")
    search_fields = ("title", "description", "company__name")
    readonly_fields = ("created_at", "updated_at")
    actions = ["close_jobs", "extract_skills"]

    @admin.action(description="Close the selected jobs")
    def close_jobs(self, request, queryset):
        updated = queryset.update(status=Job.Status.CLOSED)
        self.message_user(request, f"{updated} job(s) closed.")

    @admin.action(description="Re-extract required skills from the description")
    def extract_skills(self, request, queryset):
        for job in queryset:
            job.refresh_required_skills()
            job.save(update_fields=["required_skills"])
        self.message_user(request, f"Skills re-extracted for {queryset.count()} job(s).")
