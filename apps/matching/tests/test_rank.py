"""Tests for ranking applicants and recommending jobs.

The expected orders here were checked by hand against the fictional
demo data: Ayesha matches every skill the Django job asks for with
5 years of experience, Bilal misses one skill, Usman matches two,
and Omar matches none — so the ranking must come out in that order.
No score in the demo is perfect, which is what makes the order
meaningful: it is earned by real skill matches, not by a leak.
"""
from django.core.management import call_command
from django.test import TestCase

from apps.applications.models import Application, Candidate
from apps.jobs.models import Job
from apps.matching.rank import rank_applications, recommend_jobs, top_match


class RankingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)

    def django_job(self):
        return Job.objects.get(title="Python Django Developer")

    def test_django_job_ranking_is_ayesha_bilal_usman_omar(self):
        ranked = rank_applications(self.django_job())
        self.assertEqual(
            [a.candidate.full_name for a in ranked],
            ["Ayesha Khan", "Bilal Ahmed", "Usman Tariq", "Omar Raza"],
        )

    def test_ranking_scores_are_best_first(self):
        scores = [a.match_score for a in rank_applications(self.django_job())]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_ayesha_tops_the_django_job_with_a_good_match(self):
        top = rank_applications(self.django_job())[0]
        self.assertEqual(top.candidate.full_name, "Ayesha Khan")
        self.assertGreaterEqual(top.match_score, 60)
        self.assertEqual(top.missing_skills, [])

    def test_omar_is_last_with_no_skills_matched(self):
        last = rank_applications(self.django_job())[-1]
        self.assertEqual(last.candidate.full_name, "Omar Raza")
        self.assertEqual(last.matched_skills, [])

    def test_usman_tops_the_devops_job_with_every_skill_matched(self):
        job = Job.objects.get(title="DevOps Engineer")
        top = rank_applications(job)[0]
        self.assertEqual(top.candidate.full_name, "Usman Tariq")
        self.assertEqual(top.missing_skills, [])

    def test_omar_tops_the_react_job(self):
        job = Job.objects.get(title="React Frontend Developer")
        top = rank_applications(job)[0]
        self.assertEqual(top.candidate.full_name, "Omar Raza")

    def test_ranking_scores_unscored_applications_first(self):
        application = Application.objects.filter(
            job=self.django_job(), candidate__full_name="Ayesha Khan"
        ).first()
        application.match_score = None
        application.save(update_fields=["match_score"])
        ranked = rank_applications(self.django_job())
        self.assertIsNotNone(ranked[0].match_score)
        self.assertEqual(ranked[0].candidate.full_name, "Ayesha Khan")

    def test_ranking_an_empty_job_returns_nothing(self):
        job = Job.objects.get(title="Flutter Mobile Developer")
        # Usman applied for it in the demo; remove him so it is empty.
        Application.objects.filter(job=job).delete()
        self.assertEqual(rank_applications(job), [])

    def test_every_demo_candidate_has_a_degree_level(self):
        # Regression: BBA CVs used to extract no degree at all, which
        # cost those candidates 5 education points on every job.
        for name in ("Ayesha Khan", "Bilal Ahmed", "Sara Malik", "Omar Raza", "Hina Yousuf", "Usman Tariq"):
            candidate = Candidate.objects.get(full_name=name)
            self.assertEqual(candidate.degree_level, "Bachelor's", name)


class RecommendationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", verbosity=0)

    def test_ayshas_best_job_is_the_django_job(self):
        candidate = Candidate.objects.get(full_name="Ayesha Khan")
        job, result = top_match(candidate)
        self.assertEqual(job.title, "Python Django Developer")
        self.assertGreaterEqual(result["score"], 60)

    def test_recommendations_come_best_first(self):
        candidate = Candidate.objects.get(full_name="Ayesha Khan")
        ranked = recommend_jobs(candidate)
        scores = [result["score"] for _, result in ranked]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_closed_jobs_are_never_recommended(self):
        job = Job.objects.get(title="Python Django Developer")
        job.status = Job.Status.CLOSED
        job.save()
        candidate = Candidate.objects.get(full_name="Ayesha Khan")
        titles = [j.title for j, _ in recommend_jobs(candidate)]
        self.assertNotIn("Python Django Developer", titles)

    def test_no_open_jobs_means_no_recommendations(self):
        Job.objects.update(status=Job.Status.CLOSED)
        candidate = Candidate.objects.get(full_name="Ayesha Khan")
        self.assertEqual(recommend_jobs(candidate), [])
        self.assertIsNone(top_match(candidate))

    def test_omars_best_job_is_the_react_job(self):
        candidate = Candidate.objects.get(full_name="Omar Raza")
        job, _ = top_match(candidate)
        self.assertEqual(job.title, "React Frontend Developer")
