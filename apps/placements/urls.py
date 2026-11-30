from django.urls import path

from apps.core.navigation import not_built

app_name = "placements"

# FR7/FR8 screens: contract URLs reserved; views not built yet.
urlpatterns = [
    path("my/placement/", not_built, name="my_placement"),
    path("my/placement/checkin/", not_built, name="checkin"),
    path("mentor/checkins/", not_built, name="mentor_checkins"),
    path("mentor/checkins/<int:pk>/feedback/", not_built, name="feedback"),
    path("coordinator/placements/", not_built, name="list"),
    path("coordinator/placements/<int:pk>/complete/", not_built, name="complete"),
]
