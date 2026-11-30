from django.apps import AppConfig


class PlacementsConfig(AppConfig):
    """Placements, learning goals, check-ins and feedback (UA-2 D4)."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.placements"
    label = "placements"
