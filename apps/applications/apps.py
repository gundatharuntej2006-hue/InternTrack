from django.apps import AppConfig


class ApplicationsConfig(AppConfig):
    """Applications, status trail and recommendations (UA-2 D3)."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.applications"
    label = "applications"
