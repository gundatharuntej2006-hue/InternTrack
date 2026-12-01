"""FR2/FR3 and S1/S2 screens (UA-3 URL contract).

Views only validate input and pick templates. Every state change goes through
apps.opportunities.services (Kunal, RA-11), which locks the row, checks the
actor and writes the OpportunityEvent in the same transaction.
"""

from urllib.parse import urlencode

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.models import User
from apps.applications.models import Application
from apps.core.forms import OpportunityFilterForm, OpportunityForm, ReasonForm
from apps.core.permissions import coordinator_required, opportunities_for, org_rep_required, student_required
from apps.dashboard.services import notify

from . import services
from .models import Opportunity

CONTENT_FIELDS = ("title", "description", "eligibility", "mode", "location", "start_date", "end_date", "deadline")


def apply_service_errors(form, error):
    """Show a service ValidationError on the matching form fields."""
    if hasattr(error, "error_dict"):
        for field, msgs in error.message_dict.items():
            form.add_error(field if field in form.fields else None, msgs)
    else:
        form.add_error(None, error.messages)


def flash_errors(request, error):
    for message in error.messages:
        messages.error(request, message)


# --- Student: S1 list, S2 detail ---------------------------------------------

@student_required
def opportunity_list(request):
    filter_form = OpportunityFilterForm(request.GET or None)
    qs = opportunities_for(request.user).select_related("organization")
    if filter_form.is_valid():
        data = filter_form.cleaned_data
        if data["q"]:
            qs = qs.filter(Q(title__icontains=data["q"]) | Q(organization__name__icontains=data["q"]))
        if data["mode"]:
            qs = qs.filter(mode=data["mode"])
        if data["location"]:
            qs = qs.filter(location__icontains=data["location"])
    page_obj = Paginator(qs.order_by("deadline", "id"), 20).get_page(request.GET.get("page"))
    query = {k: v for k, v in request.GET.items() if k != "page" and v}
    return render(request, "opportunities/list.html", {
        "filter_form": filter_form, "page_obj": page_obj, "query_string": urlencode(query),
        "nav": "opportunities",
    })


@student_required
def opportunity_detail(request, pk):
    opportunity = get_object_or_404(opportunities_for(request.user).select_related("organization"), pk=pk)
    existing = Application.objects.filter(student=request.user, opportunity=opportunity).first()
    return render(request, "opportunities/detail.html", {
        "opportunity": opportunity, "existing_application": existing, "is_open": True,
        "nav": "opportunities",
    })


# --- Organization representative: O1 list, O2 draft/edit/submit ------------

def _own_opportunity(user, pk):
    return get_object_or_404(Opportunity, pk=pk, organization_id=user.organization_id)


def _mentor_choices(user):
    reps = User.objects.filter(organization_id=user.organization_id, role="ORG_REP", is_active=True)
    return [(str(rep.pk), rep.name) for rep in reps.order_by("name")]


@org_rep_required
def org_list(request):
    opportunities = (opportunities_for(request.user)
                     .annotate(applicant_count=Count("applications")).order_by("-updated_at"))
    return render(request, "opportunities/org_list.html", {"opportunities": opportunities, "nav": "opportunities"})


@org_rep_required
def opportunity_edit(request, pk=None):
    opportunity = _own_opportunity(request.user, pk) if pk else None
    if opportunity and opportunity.state not in (services.DRAFT, services.RETURNED):
        messages.error(request, "Only Draft or Returned opportunities can be edited.")
        return redirect("opportunities:org_list")

    submitting = request.method == "POST" and request.POST.get("action") == "submit"
    form_kwargs = {"mentor_choices": _mentor_choices(request.user), "submitting": submitting}
    if request.method == "POST":
        form = OpportunityForm(request.POST, **form_kwargs)
        if form.is_valid():
            data = form.cleaned_data
            changes = {field: data[field] for field in CONTENT_FIELDS}
            changes["mentor_id"] = int(data["mentor"]) if data["mentor"] else None
            target = opportunity or Opportunity(organization_id=request.user.organization_id)
            try:
                # One transaction: a failed submit also discards the draft save, so
                # the user sees their input with errors instead of a half-saved record.
                with transaction.atomic():
                    saved = services.save_draft(target, request.user, changes)
                    if submitting:
                        saved = services.submit_for_review(saved, request.user)
            except PermissionDenied:
                raise Http404("Page not found.")
            except ValidationError as error:
                apply_service_errors(form, error)
            else:
                if submitting:
                    coordinators = User.objects.filter(role="COORDINATOR", is_active=True)
                    notify(coordinators, "OPP_SUBMITTED", "An opportunity is waiting for review.",
                           "/coordinator/opportunities/")
                    messages.success(request, f"“{saved.title}” was sent to the coordinator for review.")
                else:
                    messages.success(request, f"Draft “{saved.title}” saved.")
                return redirect("opportunities:org_list")
    else:
        initial = {}
        if opportunity:
            initial = {field: getattr(opportunity, field) for field in CONTENT_FIELDS}
            initial["mentor"] = str(opportunity.mentor_id or "")
        form = OpportunityForm(initial=initial, **form_kwargs)
    return render(request, "opportunities/form.html", {
        "form": form, "opportunity": opportunity, "nav": "opportunities",
    })


@require_POST
@org_rep_required
def opportunity_submit(request, pk):
    opportunity = _own_opportunity(request.user, pk)
    try:
        services.submit_for_review(opportunity, request.user)
    except ValidationError as error:
        flash_errors(request, error)
        return redirect("opportunities:edit", pk=pk)
    messages.success(request, f"“{opportunity.title}” was sent to the coordinator for review.")
    return redirect("opportunities:org_list")


# --- Coordinator: C2 review, approve / return / close -----------------------

@coordinator_required
def review_list(request):
    base = Opportunity.objects.select_related("organization", "mentor")
    return render(request, "opportunities/review_list.html", {
        "opportunities": base.filter(state=services.PENDING_REVIEW).order_by("updated_at"),
        "published": base.filter(state=services.PUBLISHED).order_by("deadline"),
        "nav": "opportunities",
    })


def _coordinator_action(request, pk, action, success, notice=None, after=None):
    opportunity = get_object_or_404(Opportunity, pk=pk)
    try:
        updated = action(opportunity)
    except ValidationError as error:
        flash_errors(request, error)
    else:
        messages.success(request, success.format(title=updated.title))
        if notice:
            reps = User.objects.filter(organization_id=updated.organization_id, role="ORG_REP", is_active=True)
            notify(reps, notice[0], notice[1], "/org/opportunities/")
        if after:
            after(updated)
    return redirect("opportunities:review_list")


def _reason(request):
    form = ReasonForm(request.POST)
    return form.cleaned_data["reason"] if form.is_valid() else ""


@require_POST
@coordinator_required
def approve(request, pk):
    return _coordinator_action(
        request, pk, lambda o: services.approve(o, request.user), "“{title}” is published.",
        ("OPP_PUBLISHED", "Your opportunity was published."), after=_announce_to_students)


def _announce_to_students(opportunity):
    """UA-3 section 7: eligible students = active STUDENT accounts (eligibility is free text, not filtered)."""
    notify(User.objects.filter(role="STUDENT", is_active=True), "OPP_PUBLISHED",
           f"A new internship is open: {opportunity.title}.", f"/opportunities/{opportunity.pk}/")


@require_POST
@coordinator_required
def return_for_changes(request, pk):
    reason = _reason(request)
    return _coordinator_action(
        request, pk, lambda o: services.return_for_changes(o, request.user, reason),
        "“{title}” was returned to the organization.",
        ("OPP_RETURNED", "Your opportunity was returned with a comment."))


@require_POST
@coordinator_required
def close(request, pk):
    reason = _reason(request)
    return _coordinator_action(
        request, pk, lambda o: services.close(o, request.user, reason), "“{title}” is closed.")
