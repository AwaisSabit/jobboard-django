"""Home page and health check views for JobBoard."""
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import render

from apps.jobs.models import Job


def home(request):
    """Home page: a few open jobs and the headline counts."""
    open_jobs = Job.objects.filter(status=Job.Status.OPEN).order_by("-created_at")
    context = {
        "open_jobs": open_jobs[:6],
        "open_count": open_jobs.count(),
        "company_count": open_jobs.values("company").distinct().count(),
    }
    return render(request, "home.html", context)


def health(request):
    """Plain health check for uptime monitors: always 200 when Django runs."""
    return JsonResponse({"status": "ok"})
