"""JobBoard applications app URLs."""
from django.urls import path

from apps.applications import views

app_name = "applications"

urlpatterns = [
    path("apply/<int:job_pk>/", views.apply_for_job, name="apply"),
    path("employer/", views.EmployerDashboardView.as_view(), name="employer-dashboard"),
    path("candidate/", views.CandidateDashboardView.as_view(), name="candidate-dashboard"),
    path("<int:pk>/", views.application_detail, name="application-detail"),
    path("<int:pk>/status/", views.change_status, name="change-status"),
]
