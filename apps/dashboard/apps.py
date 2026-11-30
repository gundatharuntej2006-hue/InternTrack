from django.apps import AppConfig


class DashboardConfig(AppConfig):
    """Needs-action queue and in-app notices (UA-2 D5)."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.dashboard"
    label = "dashboard"
