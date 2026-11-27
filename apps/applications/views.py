"""JobBoard applications app views: apply, dashboards and status changes."""
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import TemplateView

from apps.applications.forms import ApplyForm, StatusForm
from apps.applications.models import Application, Candidate
from apps.applications.notify import send_application_received, send_status_changed
from apps.jobs.models import Job
from apps.matching.rank import rank_applications, recommend_jobs


def _get_or_update_candidate(request, data):
    """Find the candidate for this user (or email) and refresh their CV.

    A logged-in user reuses their own profile; a guest reuses the
    profile for their email address. Either way the newest CV wins.
    """
    candidate = None
    if request.user.is_authenticated:
        candidate = Candidate.objects.filter(user=request.user).first()
    if candidate is None:
        candidate = Candidate.objects.filter(email=data["email"]).first()
    if candidate is None:
        candidate = Candidate(email=data["email"])
    candidate.full_name = data["full_name"]
    candidate.phone = data.get("phone", "")
    candidate.headline = data.get("headline", "")
    candidate.cv_text = data["cv_text"]
    if data.get("cv_file"):
        candidate.cv_file = data["cv_file"]
    if request.user.is_authenticated and candidate.user is None:
        candidate.user = request.user
    candidate.extract_profile()
    candidate.save()
    return candidate


def apply_for_job(request, job_pk):
    """Apply for one open job: paste or upload a CV, get scored."""
    job = get_object_or_404(Job, pk=job_pk)
    if not job.is_open:
        messages.error(request, "That job is closed to applications.")
        return redirect(job.get_absolute_url())
    if request.user.is_authenticated:
        already = Application.objects.filter(
            job=job, candidate__user=request.user
        ).exists()
        if already:
            messages.info(request, "You have already applied for this job.")
            return redirect("applications:candidate-dashboard")

    if request.method == "POST":
        form = ApplyForm(request.POST, request.FILES)
        if form.is_valid():
            data = form.cleaned_data
            candidate = _get_or_update_candidate(request, data)
            try:
                # The inner atomic block keeps the outer transaction
                # usable when the unique constraint fires.
                with transaction.atomic():
                    application = Application.objects.create(
                        job=job, candidate=candidate, cover_note=data.get("cover_note", "")
                    )
            except IntegrityError:
                messages.info(request, "You have already applied for this job.")
                return redirect("applications:candidate-dashboard")
            result = application.score_against_job()
            application.save(update_fields=[
                "match_score", "matched_skills", "missing_skills", "breakdown"
            ])
            send_application_received(candidate, job)
            messages.success(
                request,
                f"Application sent. Your match score for this job is "
                f"{result['score']}/100 ({result['label']}).",
            )
            return redirect("applications:candidate-dashboard")
    else:
        initial = {}
        if request.user.is_authenticated:
            candidate = Candidate.objects.filter(user=request.user).first()
            if candidate:
                initial = {
                    "full_name": candidate.full_name,
                    "email": candidate.email,
                    "phone": candidate.phone,
                    "headline": candidate.headline,
                    "cv_text": candidate.cv_text,
                }
        elif getattr(request.user, "email", ""):
            initial["email"] = request.user.email
        form = ApplyForm(initial=initial)
    return render(request, "applications/apply_form.html", {"form": form, "job": job})


class EmployerDashboardView(LoginRequiredMixin, TemplateView):
    """An employer's jobs, each with its applicants ranked best-first."""

    template_name = "applications/employer_dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        jobs = (
            Job.objects.filter(posted_by=self.request.user)
            .select_related("company")
            .prefetch_related("applications__candidate")
            .order_by("-created_at")
        )
        ranked = []
        total_applications = 0
        for job in jobs:
            applications = rank_applications(job)
            total_applications += len(applications)
            ranked.append(
                {
                    "job": job,
                    "applications": applications[:10],
                    "count": len(applications),
                }
            )
        context["ranked_jobs"] = ranked
        context["total_applications"] = total_applications
        context["job_count"] = jobs.count()
        return context


class CandidateDashboardView(LoginRequiredMixin, TemplateView):
    """A candidate's applications, plus jobs the matcher recommends."""

    template_name = "applications/candidate_dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        candidate = Candidate.objects.filter(user=self.request.user).first()
        context["candidate"] = candidate
        if candidate is None:
            context["applications"] = []
            context["recommendations"] = []
            return context
        context["applications"] = (
            Application.objects.filter(candidate=candidate)
            .select_related("job", "job__company")
            .order_by("-applied_at")
        )
        applied_job_ids = {a.job_id for a in context["applications"]}
        recommendations = recommend_jobs(candidate)
        context["recommendations"] = [
            (job, result)
            for job, result in recommendations
            if job.pk not in applied_job_ids
        ][:5]
        return context


def application_detail(request, pk):
    """One application: score breakdown, skills and CV (owner or applicant)."""
    application = get_object_or_404(
        Application.objects.select_related("job", "job__company", "candidate"), pk=pk
    )
    is_owner = (
        request.user.is_authenticated
        and application.job.posted_by == request.user
    )
    is_applicant = (
        request.user.is_authenticated
        and application.candidate.user == request.user
    )
    if not (is_owner or is_applicant or request.user.is_staff):
        messages.error(request, "You cannot view that application.")
        return redirect("home")
    form = StatusForm(application=application) if is_owner else None
    return render(
        request,
        "applications/application_detail.html",
        {"application": application, "is_owner": is_owner, "form": form},
    )


def change_status(request, pk):
    """Change an application's status (POST, job owner only) and email the candidate."""
    application = get_object_or_404(Application, pk=pk)
    if request.method != "POST":
        return redirect("applications:application-detail", pk=pk)
    if not (
        request.user.is_authenticated
        and application.job.posted_by == request.user
    ):
        messages.error(request, "Only the job poster can change the status.")
        return redirect("applications:application-detail", pk=pk)
    form = StatusForm(request.POST, application=application)
    if form.is_valid():
        application.status = form.cleaned_data["status"]
        application.save(update_fields=["status", "updated_at"])
        send_status_changed(application)
        messages.success(
            request,
            f"{application.candidate.full_name} is now "
            f"{application.get_status_display()}.",
        )
    return redirect("applications:application-detail", pk=pk)
