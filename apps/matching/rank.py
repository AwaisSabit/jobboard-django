"""Rank applicants for a job, and rank jobs for a candidate.

Both directions use the same :func:`apps.matching.score.match_score`,
so the number an employer sees on an applicant is the same number
the candidate sees on the job.
"""

from apps.jobs.models import Job
from apps.matching.score import match_score


def rank_applications(job):
    """Return a job's applications best-first by match score.

    Any application without a stored score is scored (and saved)
    first, so the ranking never silently drops an applicant.
    """
    applications = list(job.applications.select_related("candidate"))
    for application in applications:
        if application.match_score is None:
            application.score_against_job()
            application.save(update_fields=[
                "match_score", "matched_skills", "missing_skills", "breakdown"
            ])
    applications.sort(key=lambda a: (-(a.match_score or 0), a.applied_at))
    return applications


def recommend_jobs(candidate, jobs=None):
    """Return (job, result) pairs for a candidate, best match first.

    Only open jobs are considered. The candidate's profile is
    enriched from the CV text when its skills are empty.
    """
    if jobs is None:
        jobs = Job.objects.filter(status=Job.Status.OPEN)
    scored = []
    for job in jobs:
        if not job.is_open:
            continue
        scored.append((job, match_score(candidate, job)))
    scored.sort(key=lambda pair: -pair[1]["score"])
    return scored


def top_match(candidate, jobs=None):
    """Return the candidate's best (job, result) pair, or None."""
    ranked = recommend_jobs(candidate, jobs)
    return ranked[0] if ranked else None
