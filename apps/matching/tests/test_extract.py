"""Tests for skill, experience and education extraction."""
from django.test import SimpleTestCase

from apps.matching.extract import (
    extract_degree_level,
    extract_degree_name,
    extract_education,
    extract_skills,
    extract_years_experience,
)


class ExtractSkillsTests(SimpleTestCase):
    def test_finds_skills_in_text(self):
        text = "Python developer with Django, REST API and Git experience."
        self.assertEqual(
            extract_skills(text), ["Python", "Django", "Git", "REST API"]
        )

    def test_matching_is_case_insensitive(self):
        self.assertIn("Python", extract_skills("PYTHON and django"))

    def test_java_does_not_match_javascript(self):
        skills = extract_skills("JavaScript developer with React.")
        self.assertIn("JavaScript", skills)
        self.assertNotIn("Java", skills)

    def test_ml_abbreviation_maps_to_machine_learning(self):
        self.assertIn("Machine Learning", extract_skills("3 years of ML work."))

    def test_longer_variant_wins_over_the_abbreviation(self):
        skills = extract_skills("Machine learning engineer, ML for short.")
        self.assertIn("Machine Learning", skills)
        self.assertEqual(skills.count("Machine Learning"), 1)

    def test_empty_text_finds_nothing(self):
        self.assertEqual(extract_skills(""), [])

    def test_sql_variants_count_once(self):
        skills = extract_skills("MySQL and PostgreSQL databases.")
        self.assertEqual(skills.count("SQL"), 1)


class ExtractYearsTests(SimpleTestCase):
    def test_years_of_experience_phrase(self):
        self.assertEqual(
            extract_years_experience("5 years of experience in Python."), 5.0
        )

    def test_experience_colon_phrase(self):
        self.assertEqual(extract_years_experience("Experience: 3 years"), 3.0)

    def test_largest_number_wins(self):
        self.assertEqual(
            extract_years_experience("2 years of experience, 5 years of experience total"),
            5.0,
        )

    def test_date_range_is_used_when_no_phrase(self):
        self.assertEqual(
            extract_years_experience("Developer, 2020 - 2024."), 4.0
        )

    def test_present_counts_to_the_current_year(self):
        self.assertEqual(
            extract_years_experience("Developer, 2022 - present."), 4.0
        )

    def test_no_dates_returns_none(self):
        self.assertIsNone(extract_years_experience("Python developer."))


class ExtractDegreeTests(SimpleTestCase):
    def test_bachelors_is_found(self):
        self.assertEqual(extract_degree_level("BS Computer Science, 2019."), "Bachelor's")

    def test_bba_counts_as_a_bachelors(self):
        # Regression: "BBA" used to come back as "" because the pattern
        # list only had "BA" as a whole word, and "BA" does not match
        # inside "BBA". BBA is a standard Pakistani degree.
        self.assertEqual(extract_degree_level("BBA, 2023."), "Bachelor's")
        self.assertEqual(extract_degree_level("BBA Marketing, 2022."), "Bachelor's")

    def test_highest_degree_wins(self):
        self.assertEqual(
            extract_degree_level("BS Computer Science. MS Data Science, 2023."),
            "Master's",
        )

    def test_phd_beats_a_masters(self):
        self.assertEqual(extract_degree_level("PhD, MS Computer Science."), "PhD")

    def test_no_degree_returns_empty(self):
        self.assertEqual(extract_degree_level("Python developer."), "")

    def test_degree_name_is_found(self):
        self.assertEqual(
            extract_degree_name("BS in Computer Science, 2021."),
            "BS Computer Science",
        )

    def test_extract_education_returns_the_full_picture(self):
        education = extract_education("BS Computer Science, 2019. MS Data Science, 2022.")
        self.assertEqual(education["level"], "Master's")
        self.assertEqual(education["degree"], "BS Computer Science")
        self.assertEqual(education["years"], [2019, 2022])
