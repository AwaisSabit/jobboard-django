"""JobBoard matching app: the CV-to-job scoring engine.

This app has no models of its own. It vendors the scoring approach
from CVMatch (TF-IDF + cosine similarity, skill extraction, experience
and education fit) so JobBoard runs standalone, with no dependency on
the sibling cvmatch package.
"""
from django.apps import AppConfig


class MatchingConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.matching"
