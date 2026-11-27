"""Email notifications for JobBoard (console backend in dev).

Kept light on purpose: one email when an application lands, one
when its status changes. In dev these print to the console; point
EMAIL_BACKEND at a real backend to send them for real.
"""
from django.core.mail import send_mail

FROM = "JobBoard <noreply@jobboard.local>"


def send_application_received(candidate, job):
    """Confirm to the candidate that the application arrived."""
    send_mail(
        subject=f"Application received: {job.title} at {job.company.name}",
        message=(
            f"Hi {candidate.full_name},\n\n"
            f"Your application for {job.title} at {job.company.name} "
            f"has been received. The employer will review it and let "
            f"you know if you are shortlisted.\n\n"
            f"JobBoard"
        ),
        from_email=FROM,
        recipient_list=[candidate.email],
        fail_silently=True,
    )


def send_status_changed(application):
    """Tell the candidate their application status changed."""
    job = application.job
    candidate = application.candidate
    send_mail(
        subject=(
            f"Update on your application: {job.title} at {job.company.name}"
        ),
        message=(
            f"Hi {candidate.full_name},\n\n"
            f"Your application for {job.title} at {job.company.name} "
            f"is now: {application.get_status_display()}.\n\n"
            f"JobBoard"
        ),
        from_email=FROM,
        recipient_list=[candidate.email],
        fail_silently=True,
    )
