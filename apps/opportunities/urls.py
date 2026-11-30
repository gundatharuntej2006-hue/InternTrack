from django.urls import path

from . import views

app_name = "opportunities"

urlpatterns = [
    path("opportunities/", views.opportunity_list, name="list"),
    path("opportunities/<int:pk>/", views.opportunity_detail, name="detail"),
    path("org/opportunities/", views.org_list, name="org_list"),
    path("org/opportunities/new/", views.opportunity_edit, name="create"),
    path("org/opportunities/<int:pk>/edit/", views.opportunity_edit, name="edit"),
    path("org/opportunities/<int:pk>/submit/", views.opportunity_submit, name="submit"),
    path("coordinator/opportunities/", views.review_list, name="review_list"),
    path("coordinator/opportunities/<int:pk>/approve/", views.approve, name="approve"),
    path("coordinator/opportunities/<int:pk>/return/", views.return_for_changes, name="return"),
    path("coordinator/opportunities/<int:pk>/close/", views.close, name="close"),
]
