from django.urls import path

from apps.core.navigation import not_built

from . import views

app_name = "dashboard"

urlpatterns = [
    path("coordinator/", views.queue, name="queue"),
    path("notices/", views.notices, name="notices"),
    path("coordinator/export.csv", not_built, name="export"),  # FR11 (Could)
]
