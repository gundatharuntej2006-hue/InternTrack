from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Users, organizations and sign-in (UA-2 D1)."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
    label = "accounts"
