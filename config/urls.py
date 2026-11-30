"""Root URL configuration for InternTrack (paths follow the UA-3 URL contract)."""

from django.contrib import admin
from django.urls import include, path

from apps.core.navigation import home

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", home, name="home"),
    path("", include("apps.core.urls")),
    path("", include("apps.accounts.urls")),
    path("", include("apps.opportunities.urls")),
    path("", include("apps.applications.urls")),
    path("", include("apps.placements.urls")),
    path("", include("apps.dashboard.urls")),
]
