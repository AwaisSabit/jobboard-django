"""Score a candidate against a job.

The headline score is 0–100 and combines four parts:

- text similarity (TF-IDF cosine similarity) — 40 points
- skill match (share of the job's required skills found) — 35 points
- experience fit (candidate years vs the job's minimum) — 15 points
- education fit (candidate degree level vs the job's minimum) — 10 points

The weighting follows CVMatch (50 text / 35 skills / 15 experience),
with 10 points moved from text similarity to education so the score
also reflects the degree the job asks for. Every part is a real
computed value; nothing is hardcoded.

Scores are returned as plain dicts so views and templates can use
them without importing a model class.
"""

from sklearn.metrics.pairwise import cosine_similarity

from apps.matching.clean import tokenise
from apps.matching.extract import RANK, enrich_cv, enrich_job
from apps.matching.vectorise import vectorise_pair


def cosine_score(cv_text, job_text):
    """Cosine similarity (0–1) between a CV and a job, via TF-IDF."""
    if not cv_text.strip() or not job_text.strip():
        return 0.0
    cv_vector, job_vector, _ = vectorise_pair(cv_text, job_text)
    return float(cosine_similarity(cv_vector, job_vector)[0][0])


def keyword_overlap(cv_text, job_text):
    """Share of the job's meaningful words that also appear in the CV."""
    job_words = set(tokenise(job_text))
    if not job_words:
        return 0.0
    cv_words = set(tokenise(cv_text))
    return len(job_words & cv_words) / len(job_words)


def skill_match_score(cv_skills, job_skills):
    """Share of the job's required skills found in the CV (0–1)."""
    if not job_skills:
        return 1.0
    matched = set(cv_skills) & set(job_skills)
    return len(matched) / len(job_skills)


def experience_fit_score(cv_years, min_years):
    """How well the CV's experience fits the job's minimum (0–1).

    Full marks at or above the minimum, partial marks below it, and
    full marks when the job states no minimum.
    """
    if min_years is None:
        return 1.0
    if cv_years is None:
        return 0.5
    if cv_years >= min_years:
        return 1.0
    if min_years <= 0:
        return 1.0
    return max(0.0, cv_years / min_years)


def education_fit_score(candidate_level, min_level):
    """How well the candidate's degree fits the job's minimum (0–1).

    Full marks when the candidate meets or beats the minimum, half
    marks one level below it, and no marks further below. An unknown
    candidate level scores half marks — the CV may simply not state
    a degree — and a job with no minimum always scores full marks.
    """
    if not min_level:
        return 1.0
    if not candidate_level:
        return 0.5
    candidate_rank = RANK.get(candidate_level, 0)
    minimum_rank = RANK.get(min_level, 0)
    if candidate_rank >= minimum_rank:
        return 1.0
    if candidate_rank == minimum_rank - 1:
        return 0.5
    return 0.0


SCORE_BANDS = [
    (80, "Excellent match"),
    (60, "Good match"),
    (40, "Fair match"),
    (20, "Weak match"),
    (0, "Poor match"),
]


def score_label(score):
    """Plain-language band for a 0–100 score."""
    for threshold, label in SCORE_BANDS:
        if score >= threshold:
            return label
    return "Poor match"


def missing_skills(cv_skills, job_skills):
    """Skills the job needs that the CV does not show, in job order."""
    cv_set = set(cv_skills)
    return [skill for skill in job_skills if skill not in cv_set]


def match_score(candidate, job):
    """Score one candidate against one job and return a result dict.

    The candidate and job are enriched (skills, experience, degree)
    from their text when those fields are empty. The result dict has
    ``score`` (0–100), the four part values, ``matched_skills``,
    ``missing_skills``, ``keyword_overlap``, ``label`` and a
    ``breakdown`` of points per part.
    """
    if not getattr(candidate, "skills", None):
        enrich_cv(candidate)
    if not getattr(job, "required_skills", None) and getattr(job, "description", ""):
        enrich_job(job)

    similarity = cosine_score(candidate.cv_text, job.description)
    skill_score = skill_match_score(candidate.skills, job.required_skills)
    experience = experience_fit_score(
        candidate.years_experience, job.min_experience_years
    )
    education = education_fit_score(candidate.degree_level, job.min_education)
    score = round(
        40 * similarity + 35 * skill_score + 15 * experience + 10 * education, 1
    )
    matched = [s for s in job.required_skills if s in candidate.skills]
    missing = missing_skills(candidate.skills, job.required_skills)
    overlap = keyword_overlap(candidate.cv_text, job.description)
    result = {
        "candidate": candidate.full_name,
        "job": job.title,
        "score": score,
        "label": score_label(score),
        "similarity": round(similarity, 3),
        "skill_score": round(skill_score, 3),
        "experience_score": round(experience, 3),
        "education_score": round(education, 3),
        "matched_skills": matched,
        "missing_skills": missing,
        "keyword_overlap": round(overlap, 3),
    }
    result["breakdown"] = {
        "text similarity": {
            "value": result["similarity"],
            "points": round(40 * similarity, 1),
            "max_points": 40,
        },
        "skill match": {
            "value": result["skill_score"],
            "points": round(35 * skill_score, 1),
            "max_points": 35,
        },
        "experience fit": {
            "value": result["experience_score"],
            "points": round(15 * experience, 1),
            "max_points": 15,
        },
        "education fit": {
            "value": result["education_score"],
            "points": round(10 * education, 1),
            "max_points": 10,
        },
        "total": {"value": score, "points": score, "max_points": 100},
    }
    return result
