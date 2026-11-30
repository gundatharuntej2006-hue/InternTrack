"""S3/S4 (student), O3 (organization) and C3 (coordinator list) screens."""

from urllib.parse import urlencode

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db.models import Prefetch
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.core.forms import ApplicationFilterForm, ApplicationForm, RecommendationForm
from apps.core.permissions import (
    applications_for, coordinator_required, opportunities_for, org_rep_required, student_required,
)
from apps.opportunities.models import Opportunity
from apps.opportunities.views import apply_service_errors, flash_errors

from . import services
from .models import Application, Recommendation, StatusEvent

# Student pages never load the internal note column at all (AC6.3).
PUBLIC_EVENTS = Prefetch(
    "events", queryset=StatusEvent.objects.defer("internal_note").select_related("actor").order_by("created_at", "id"),
    to_attr="public_events",
)


@student_required
def apply(request, pk):
    opportunity = get_object_or_404(opportunities_for(request.user).select_related("organization"), pk=pk)
    existing = Application.objects.filter(student=request.user, opportunity=opportunity).first()
    if existing:
        messages.info(request, services.ALREADY_APPLIED_MESSAGE)
        return redirect("applications:my_list")
    if request.method == "POST":
        form = ApplicationForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            answers = {"year of study": data["year_of_study"], "skills": data["skills"]}
            try:
                services.apply(request.user, opportunity, statement=data["statement"], eligibility_answers=answers)
            except services.AlreadyApplied:
                messages.info(request, services.ALREADY_APPLIED_MESSAGE)
                return redirect("applications:my_list")
            except ValidationError as error:
                apply_service_errors(form, error)
            else:
                messages.success(request, f"Application sent for “{opportunity.title}”. "
                                          "Your receipt and status are below.")
                return redirect("applications:my_list")
    else:
        year = request.user.year_of_study
        form = ApplicationForm(initial={"year_of_study": str(year) if year else ""})
    return render(request, "applications/apply.html", {
        "opportunity": opportunity, "form": form, "nav": "opportunities",
    })


@student_required
def my_list(request):
    applications = (applications_for(request.user)
                    .select_related("opportunity__organization").prefetch_related(PUBLIC_EVENTS))
    return render(request, "applications/my_list.html", {"applications": applications, "nav": "applications"})


@org_rep_required
def applicants(request, pk):
    opportunity = get_object_or_404(opportunities_for(request.user), pk=pk)
    mine = Prefetch("recommendations", to_attr="my_recommendations",
                    queryset=Recommendation.objects.filter(representative=request.user))
    applications = list(opportunity.applications.select_related("student").prefetch_related(mine)
                        .order_by("submitted_at"))
    for app in applications:
        app.my_recommendation = app.my_recommendations[0] if app.my_recommendations else None
    return render(request, "applications/applicants.html", {
        "opportunity": opportunity, "applications": applications, "nav": "opportunities",
    })


@require_POST
@org_rep_required
def recommend(request, pk):
    application = get_object_or_404(applications_for(request.user), pk=pk)
    form = RecommendationForm(request.POST)
    if not form.is_valid():
        for field_errors in form.errors.values():
            for message in field_errors:
                messages.error(request, message)
    else:
        try:
            services.recommend(request.user, application, **form.cleaned_data)
        except PermissionDenied:
            raise Http404("Page not found.")
        except ValidationError as error:
            flash_errors(request, error)
        else:
            messages.success(request, f"Recommendation sent to the coordinator for {application.student.name}.")
    return redirect("applications:applicants", pk=application.opportunity_id)


@coordinator_required
def review_list(request):
    opportunity_choices = [(str(o.pk), o.title) for o in Opportunity.objects.exclude(applications=None).order_by("title")]
    filter_form = ApplicationFilterForm(request.GET or None, opportunity_choices=opportunity_choices)
    qs = Application.objects.select_related("student", "opportunity").prefetch_related(
        Prefetch("recommendations", to_attr="recs", queryset=Recommendation.objects.order_by("-created_at", "-id")))
    if filter_form.is_valid():
        if filter_form.cleaned_data["opportunity"]:
            qs = qs.filter(opportunity_id=filter_form.cleaned_data["opportunity"])
        if filter_form.cleaned_data["status"]:
            qs = qs.filter(status=filter_form.cleaned_data["status"])
    page_obj = Paginator(qs.order_by("submitted_at", "id"), 20).get_page(request.GET.get("page"))
    for app in page_obj:
        app.latest_recommendation = app.recs[0] if app.recs else None
    query = {k: v for k, v in request.GET.items() if k != "page" and v}
    return render(request, "applications/review_list.html", {
        "filter_form": filter_form, "page_obj": page_obj, "query_string": urlencode(query), "nav": "applications",
    })
