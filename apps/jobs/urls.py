"""JobBoard jobs app URLs."""
from django.urls import path

from apps.jobs import views

app_name = "jobs"

urlpatterns = [
    path("", views.JobListView.as_view(), name="list"),
    path("post/", views.JobCreateView.as_view(), name="create"),
    path("company/new/", views.CompanyCreateView.as_view(), name="company-create"),
    path("<int:pk>/", views.JobDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.JobUpdateView.as_view(), name="edit"),
    path("<int:pk>/close/", views.close_job, name="close"),
]
