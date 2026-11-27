"""Tests for the matching score: parts, bands and the headline number."""
from django.test import SimpleTestCase

from apps.matching.score import (
    cosine_score,
    education_fit_score,
    experience_fit_score,
    keyword_overlap,
    match_score,
    missing_skills,
    score_label,
    skill_match_score,
)


class FakeCandidate:
    """A stand-in for Candidate with the attributes the scorer reads."""

    def __init__(self, name, cv_text, skills=None, years=None, degree=""):
        self.full_name = name
        self.cv_text = cv_text
        self.skills = skills if skills is not None else []
        self.years_experience = years
        self.degree_level = degree


class FakeJob:
    """A stand-in for Job with the attributes the scorer reads."""

    def __init__(self, title, description, skills=None, min_years=None, min_edu=""):
        self.title = title
        self.description = description
        self.required_skills = skills if skills is not None else []
        self.min_experience_years = min_years
        self.min_education = min_edu


AYESHA_CV = (
    "Ayesha Khan\n"
    "Python Developer\n"
    "5 years of experience building web applications with Python and Django.\n"
    "Skills: Python, Django, REST API, SQL, Git, Docker.\n"
    "Education: BS Computer Science, 2019."
)

DJANGO_JOB_TEXT = (
    "We are looking for a Python developer to build and maintain web "
    "applications with Django. You will design REST APIs, write SQL "
    "queries, review code with Git, and ship features with the team. "
    "3 years of experience with Python and Django required."
)


def django_job():
    job = FakeJob("Python Django Developer", DJANGO_JOB_TEXT)
    job.min_experience_years = 3
    job.min_education = "Bachelor's"
    return job


class CosineScoreTests(SimpleTestCase):
    def test_identical_texts_score_one(self):
        self.assertAlmostEqual(cosine_score("python django", "python django"), 1.0)

    def test_empty_text_scores_zero(self):
        self.assertEqual(cosine_score("", "python django"), 0.0)
        self.assertEqual(cosine_score("python django", ""), 0.0)

    def test_unrelated_texts_score_low(self):
        self.assertLess(cosine_score("cooking recipes baking", "python django git"), 0.2)


class SkillMatchTests(SimpleTestCase):
    def test_all_skills_matched(self):
        self.assertEqual(
            skill_match_score(["Python", "Django"], ["Python", "Django"]), 1.0
        )

    def test_half_the_skills_matched(self):
        self.assertEqual(
            skill_match_score(["Python"], ["Python", "Django"]), 0.5
        )

    def test_no_skills_matched(self):
        self.assertEqual(skill_match_score(["Java"], ["Python", "Django"]), 0.0)

    def test_a_job_with_no_required_skills_scores_full(self):
        self.assertEqual(skill_match_score([], []), 1.0)


class ExperienceFitTests(SimpleTestCase):
    def test_at_or_above_the_minimum_scores_full(self):
        self.assertEqual(experience_fit_score(5.0, 3), 1.0)
        self.assertEqual(experience_fit_score(3.0, 3), 1.0)

    def test_below_the_minimum_scores_partially(self):
        self.assertAlmostEqual(experience_fit_score(1.0, 2), 0.5)

    def test_no_minimum_scores_full(self):
        self.assertEqual(experience_fit_score(1.0, None), 1.0)

    def test_unknown_experience_scores_half(self):
        self.assertEqual(experience_fit_score(None, 3), 0.5)


class EducationFitTests(SimpleTestCase):
    def test_meeting_the_minimum_scores_full(self):
        self.assertEqual(education_fit_score("Bachelor's", "Bachelor's"), 1.0)
        self.assertEqual(education_fit_score("Master's", "Bachelor's"), 1.0)

    def test_one_level_below_scores_half(self):
        self.assertEqual(education_fit_score("Diploma", "Bachelor's"), 0.5)

    def test_two_levels_below_scores_zero(self):
        self.assertEqual(education_fit_score("Matric", "Bachelor's"), 0.0)

    def test_no_minimum_scores_full(self):
        self.assertEqual(education_fit_score("Matric", ""), 1.0)
        self.assertEqual(education_fit_score("", ""), 1.0)

    def test_unknown_candidate_level_scores_half(self):
        self.assertEqual(education_fit_score("", "Master's"), 0.5)


class ScoreLabelTests(SimpleTestCase):
    def test_bands(self):
        self.assertEqual(score_label(90), "Excellent match")
        self.assertEqual(score_label(80), "Excellent match")
        self.assertEqual(score_label(79.9), "Good match")
        self.assertEqual(score_label(60), "Good match")
        self.assertEqual(score_label(40), "Fair match")
        self.assertEqual(score_label(20), "Weak match")
        self.assertEqual(score_label(0), "Poor match")


class MatchScoreTests(SimpleTestCase):
    def test_strong_candidate_scores_high_with_all_skills_matched(self):
        candidate = FakeCandidate("Ayesha Khan", AYESHA_CV)
        result = match_score(candidate, django_job())
        self.assertGreaterEqual(result["score"], 60)
        self.assertEqual(result["label"], "Good match")
        self.assertEqual(
            result["matched_skills"],
            ["Python", "SQL", "Django", "Git", "REST API"],
        )
        self.assertEqual(result["missing_skills"], [])
        self.assertEqual(result["skill_score"], 1.0)
        self.assertEqual(result["experience_score"], 1.0)
        self.assertEqual(result["education_score"], 1.0)

    def test_weak_candidate_scores_low_with_no_skills_matched(self):
        candidate = FakeCandidate(
            "Omar Raza",
            "Omar Raza\nFrontend Developer\n4 years of experience with React "
            "and JavaScript. Skills: Java, JavaScript, React, Node.js, HTML, CSS.",
        )
        result = match_score(candidate, django_job())
        self.assertLess(result["score"], 40)
        self.assertEqual(result["matched_skills"], [])
        self.assertEqual(
            result["missing_skills"],
            ["Python", "SQL", "Django", "Git", "REST API"],
        )

    def test_breakdown_points_add_up_to_the_score(self):
        candidate = FakeCandidate("Ayesha Khan", AYESHA_CV)
        result = match_score(candidate, django_job())
        parts = result["breakdown"]
        total = sum(
            parts[name]["points"]
            for name in ("text similarity", "skill match", "experience fit", "education fit")
        )
        self.assertAlmostEqual(total, result["score"], places=1)
        self.assertEqual(parts["total"]["max_points"], 100)

    def test_missing_skills_keeps_job_order(self):
        self.assertEqual(
            missing_skills(["Python"], ["Python", "Django", "Git"]),
            ["Django", "Git"],
        )

    def test_keyword_overlap_is_a_share_of_the_job_words(self):
        overlap = keyword_overlap("python django developer", "python django git")
        self.assertGreater(overlap, 0)
        self.assertLessEqual(overlap, 1.0)
