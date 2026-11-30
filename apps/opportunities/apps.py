from django.apps import AppConfig


class OpportunitiesConfig(AppConfig):
    """Opportunity drafting, review and publication (UA-2 D2)."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.opportunities"
    label = "opportunities"
