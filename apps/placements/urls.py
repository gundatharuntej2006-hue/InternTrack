from django.urls import path

from . import views

app_name = "placements"

urlpatterns = [
    path("my/placement/", views.my_placement, name="my_placement"),
    path("my/placement/checkin/", views.checkin, name="checkin"),
    path("mentor/checkins/", views.mentor_checkins, name="mentor_checkins"),
    path("mentor/checkins/<int:pk>/feedback/", views.feedback, name="feedback"),
    path("coordinator/placements/", views.placement_list, name="list"),
    path("coordinator/placements/<int:pk>/", views.placement_detail, name="detail"),
    path("coordinator/placements/<int:pk>/complete/", views.complete, name="complete"),
]
