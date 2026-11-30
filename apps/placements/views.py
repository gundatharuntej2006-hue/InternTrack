"""S5/S6 (student), O4 (mentor) and C5 (coordinator) placement screens (FR7 read, FR8, FR9 overdue)."""

from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Max
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.core.forms import CheckInForm, FeedbackForm
from apps.core.permissions import coordinator_required, org_rep_required, placements_for, student_required
from apps.dashboard.queue import overdue_placements
from apps.opportunities.views import apply_service_errors, flash_errors

from . import services
from .models import CheckIn, Placement


def _student_placement(user):
    """The student's active placement, else their most recent one (read-only)."""
    qs = placements_for(user).select_related("mentor", "application__opportunity__organization")
    return qs.filter(state=Placement.State.ACTIVE).first() or qs.first()


@student_required
def my_placement(request):
    placement = _student_placement(request.user)
    context = {"placement": placement, "nav": "placement"}
    if placement:
        this_week = services.week_start(services.project_today())
        checkins = placement.checkins.select_related("goal", "feedback__mentor")
        context.update(goals=placement.goals.all(), checkins=checkins, this_week=this_week,
                       can_submit_this_week=not any(c.week_start == this_week for c in checkins))
    return render(request, "placements/my_placement.html", context)


@student_required
def checkin(request):
    placement = services.active_placement(request.user)
    if placement is None:
        messages.error(request, services.NO_ACTIVE_PLACEMENT_MESSAGE)
        return redirect("placements:my_placement")
    this_week = services.week_start(services.project_today())
    if placement.checkins.filter(week_start=this_week).exists():
        messages.info(request, services.DUPLICATE_CHECKIN_MESSAGE)
        return redirect("placements:my_placement")
    goal_choices = [(str(g.pk), g.text) for g in placement.goals.all()]
    form = CheckInForm(request.POST or None, goal_choices=goal_choices)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            services.submit_checkin(request.user, goal_id=data["goal"], accomplishment=data["accomplishment"],
                                    blocker=data["blocker"], next_step=data["next_step"])
        except ValidationError as error:
            apply_service_errors(form, error)
        else:
            messages.success(request, "Check-in sent to your mentor.")
            return redirect("placements:my_placement")
    return render(request, "placements/checkin_form.html", {
        "form": form, "week_start": this_week, "nav": "placement",
    })


@org_rep_required
def mentor_checkins(request):
    """Only check-ins of placements this representative is assigned to mentor (not the whole organization)."""
    checkins = list(CheckIn.objects.filter(placement__in=placements_for(request.user))
                    .select_related("placement__student", "placement__application__opportunity", "goal",
                                    "feedback"))
    checkins.sort(key=lambda c: (hasattr(c, "feedback"), -c.week_start.toordinal()))  # unanswered first
    return render(request, "placements/mentor_checkins.html", {"checkins": checkins, "nav": "checkins"})


@require_POST
@org_rep_required
def feedback(request, pk):
    checkin = get_object_or_404(CheckIn.objects.filter(placement__in=placements_for(request.user)), pk=pk)
    form = FeedbackForm(request.POST)
    if not form.is_valid():
        flash_errors(request, ValidationError(form.errors["comment"]))
    else:
        try:
            services.give_feedback(request.user, checkin, comment=form.cleaned_data["comment"])
        except PermissionDenied:
            raise Http404("Page not found.")
        except ValidationError as error:
            flash_errors(request, error)
        else:
            messages.success(request, f"Feedback sent to {checkin.placement.student.name}.")
    return redirect("placements:mentor_checkins")


@coordinator_required
def placement_list(request):
    overdue_ids = {p.pk for p, _ in overdue_placements()}
    overdue_only = request.GET.get("overdue") == "1"
    placements = (Placement.objects.select_related("student", "mentor", "application__opportunity")
                  .annotate(last_checkin_week=Max("checkins__week_start")).order_by("state", "student__name"))
    if overdue_only:
        placements = placements.filter(pk__in=overdue_ids)
    placements = list(placements)
    for p in placements:
        p.is_overdue = p.pk in overdue_ids
    return render(request, "placements/list.html", {
        "placements": placements, "overdue_only": overdue_only, "nav": "placements",
    })


@coordinator_required
def placement_detail(request, pk):
    """C6 placement detail (AC8.3): the coordinator reads goals, every check-in and the mentor's feedback."""
    placement = get_object_or_404(
        Placement.objects.select_related("student", "mentor", "completed_by",
                                         "application__opportunity__organization"), pk=pk)
    overdue_weeks = dict((p.pk, weeks) for p, weeks in overdue_placements()).get(placement.pk, [])
    return render(request, "placements/detail.html", {
        "placement": placement, "goals": placement.goals.all(), "overdue_weeks": overdue_weeks,
        "checkins": placement.checkins.select_related("goal", "feedback__mentor"), "nav": "placements",
    })


@require_POST
@coordinator_required
def complete(request, pk):
    placement = get_object_or_404(Placement.objects.select_related("student"), pk=pk)
    try:
        services.complete(request.user, placement)
    except ValidationError as error:
        flash_errors(request, error)
    else:
        messages.success(request, f"Placement for {placement.student.name} marked completed.")
    if request.POST.get("next") == "detail":
        return redirect("placements:detail", pk=placement.pk)
    return redirect("placements:list")
