"""JobBoard jobs app views: browse, post, edit and close jobs."""
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from apps.jobs.forms import CompanyForm, JobForm
from apps.jobs.models import Company, Job


class JobListView(ListView):
    """Browse open jobs with search, filters, sorting and pagination."""

    model = Job
    template_name = "jobs/job_list.html"
    context_object_name = "jobs"
    paginate_by = 10

    def get_queryset(self):
        jobs = Job.objects.filter(status=Job.Status.OPEN).select_related("company")
        query = self.request.GET.get("q", "").strip()
        if query:
            jobs = jobs.filter(
                Q(title__icontains=query)
                | Q(description__icontains=query)
                | Q(company__name__icontains=query)
                | Q(location__icontains=query)
            )
        location = self.request.GET.get("location", "").strip()
        if location:
            jobs = jobs.filter(location__icontains=location)
        job_type = self.request.GET.get("job_type", "")
        if job_type in dict(Job.JobType.choices):
            jobs = jobs.filter(job_type=job_type)
        salary_min = self.request.GET.get("salary_min", "").strip()
        if salary_min.isdigit():
            jobs = jobs.filter(salary_max__gte=int(salary_min))
        sort = self.request.GET.get("sort", "newest")
        if sort == "salary":
            jobs = jobs.order_by("-salary_max", "-created_at")
        elif sort == "salary_asc":
            jobs = jobs.order_by("salary_min", "-created_at")
        else:
            jobs = jobs.order_by("-created_at")
        return jobs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filters"] = {
            "q": self.request.GET.get("q", ""),
            "location": self.request.GET.get("location", ""),
            "job_type": self.request.GET.get("job_type", ""),
            "salary_min": self.request.GET.get("salary_min", ""),
            "sort": self.request.GET.get("sort", "newest"),
        }
        context["job_types"] = Job.JobType.choices
        context["locations"] = (
            Job.objects.filter(status=Job.Status.OPEN)
            .values_list("location", flat=True)
            .distinct()
            .order_by("location")
        )
        return context


class JobDetailView(DetailView):
    """One job, with its skills, salary and application count."""

    model = Job
    template_name = "jobs/job_detail.html"
    context_object_name = "job"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        job = self.object
        context["is_owner"] = (
            self.request.user.is_authenticated and job.posted_by == self.request.user
        )
        context["application_count"] = job.applications.count()
        if self.request.user.is_authenticated:
            from apps.applications.models import Application

            context["has_applied"] = Application.objects.filter(
                job=job, candidate__user=self.request.user
            ).exists()
        else:
            context["has_applied"] = False
        return context


class OwnerRequiredMixin(UserPassesTestMixin):
    """Only the user who posted the job may change it."""

    def test_func(self):
        job = self.get_object()
        return self.request.user.is_authenticated and job.posted_by == self.request.user


class JobCreateView(LoginRequiredMixin, CreateView):
    """Post a new job. The poster becomes the job's owner."""

    model = Job
    form_class = JobForm
    template_name = "jobs/job_form.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.posted_by = self.request.user
        response = super().form_valid(form)
        self.object.refresh_required_skills()
        self.object.save(update_fields=["required_skills"])
        messages.success(self.request, f"Job '{self.object.title}' posted.")
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["has_company"] = Company.objects.filter(
            owner=self.request.user
        ).exists()
        return context


class JobUpdateView(LoginRequiredMixin, OwnerRequiredMixin, UpdateView):
    """Edit a job the user posted. Skills are re-extracted on save."""

    model = Job
    form_class = JobForm
    template_name = "jobs/job_form.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        response = super().form_valid(form)
        self.object.refresh_required_skills()
        self.object.save(update_fields=["required_skills"])
        messages.success(self.request, f"Job '{self.object.title}' updated.")
        return response


class CompanyCreateView(LoginRequiredMixin, CreateView):
    """Create a company, then go straight to posting a job for it."""

    model = Company
    form_class = CompanyForm
    template_name = "jobs/company_form.html"
    success_url = reverse_lazy("jobs:create")

    def form_valid(self, form):
        form.instance.owner = self.request.user
        messages.success(self.request, f"Company '{form.instance.name}' created.")
        return super().form_valid(form)


def close_job(request, pk):
    """Close a job (POST only, owner only) so it stops taking applications."""
    job = get_object_or_404(Job, pk=pk)
    if request.method == "POST":
        if request.user.is_authenticated and job.posted_by == request.user:
            job.status = Job.Status.CLOSED
            job.save(update_fields=["status"])
            messages.success(request, f"Job '{job.title}' closed.")
        else:
            messages.error(request, "Only the job poster can close it.")
    return redirect(job.get_absolute_url())
