from django.urls import path

from apps.core.navigation import not_built

from . import views

app_name = "applications"

urlpatterns = [
    path("opportunities/<int:pk>/apply/", views.apply, name="apply"),
    path("my/applications/", views.my_list, name="my_list"),
    path("org/opportunities/<int:pk>/applicants/", views.applicants, name="applicants"),
    path("org/applications/<int:pk>/recommend/", views.recommend, name="recommend"),
    path("coordinator/applications/", views.review_list, name="review_list"),
    # FR6/FR7 decision + placement creation: owner being confirmed (PM-11).
    path("coordinator/applications/<int:pk>/decide/", not_built, name="decide"),
]
