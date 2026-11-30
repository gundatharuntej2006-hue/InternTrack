"""FR8 weekly check-in, assigned-mentor feedback and placement completion (DT-14).

Weeks start on Monday in the project timezone (state-rules.md). One check-in
per placement per week and one feedback per check-in are enforced here and
backed by database unique constraints.
"""

from datetime import timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.dashboard.services import notify

from .models import CheckIn, Feedback, Placement

NO_ACTIVE_PLACEMENT_MESSAGE = "You do not have an active placement."
DUPLICATE_CHECKIN_MESSAGE = "You already submitted a check-in for this week."
GOAL_NOT_OURS_MESSAGE = "Choose one of your placement's learning goals."
DUPLICATE_FEEDBACK_MESSAGE = "Feedback was already sent for this check-in."
NOT_ACTIVE_MESSAGE = "Only an active placement can be completed."
NEEDS_CHECKIN_MESSAGE = "A placement can be completed only after at least one check-in."


def project_today():
    return timezone.localdate(timezone=ZoneInfo(settings.DISPLAY_TIME_ZONE))


def week_start(day):
    return day - timedelta(days=day.weekday())


def _require(actor, role):
    if not (getattr(actor, "is_authenticated", False) and actor.is_active and actor.role == role):
        raise PermissionDenied("This action is not permitted for this account.")


def active_placement(student):
    return Placement.objects.filter(student=student, state=Placement.State.ACTIVE).first()


def _required_text(errors, field, value, message):
    if not isinstance(value, str) or not value.strip():
        errors[field] = message
        return ""
    return value.strip()


@transaction.atomic
def submit_checkin(student, *, goal_id, accomplishment, next_step, blocker="", today=None):
    """AC8.1/AC8.2: one note per placement/week, tied to a goal of the student's own active placement."""
    _require(student, "STUDENT")
    placement = (Placement.objects.select_for_update()
                 .filter(student=student, state=Placement.State.ACTIVE).first())
    if placement is None:
        raise ValidationError(NO_ACTIVE_PLACEMENT_MESSAGE, code="no_placement")
    errors = {}
    accomplishment = _required_text(errors, "accomplishment", accomplishment, "Say what you completed this week.")
    next_step = _required_text(errors, "next_step", next_step, "Say what you will do next.")
    goal = placement.goals.filter(pk=goal_id).first() if str(goal_id).isdigit() else None
    if goal is None:
        errors["goal"] = GOAL_NOT_OURS_MESSAGE
    if errors:
        raise ValidationError(errors)
    week = week_start(today or project_today())
    if placement.checkins.filter(week_start=week).exists():
        raise ValidationError(DUPLICATE_CHECKIN_MESSAGE, code="duplicate")
    try:
        with transaction.atomic():
            checkin = CheckIn.objects.create(
                placement=placement, goal=goal, week_start=week, accomplishment=accomplishment,
                blocker=(blocker or "").strip(), next_step=next_step,
            )
    except IntegrityError:
        raise ValidationError(DUPLICATE_CHECKIN_MESSAGE, code="duplicate")
    notify([placement.mentor], "CHECKIN_SUBMITTED", "A new weekly check-in is waiting for your feedback.",
           "/mentor/checkins/")
    return checkin


@transaction.atomic
def give_feedback(mentor, checkin, *, comment):
    """AC8.3: only the assigned mentor responds, once per check-in."""
    _require(mentor, "ORG_REP")
    locked = CheckIn.objects.select_for_update().select_related("placement").get(pk=checkin.pk)
    if locked.placement.mentor_id != mentor.pk:
        raise PermissionDenied("You are not the assigned mentor for this placement.")
    if not isinstance(comment, str) or not comment.strip():
        raise ValidationError({"comment": "Write your feedback."})
    if Feedback.objects.filter(checkin=locked).exists():
        raise ValidationError(DUPLICATE_FEEDBACK_MESSAGE, code="duplicate")
    try:
        with transaction.atomic():
            feedback = Feedback.objects.create(checkin=locked, mentor=mentor, comment=comment.strip())
    except IntegrityError:
        raise ValidationError(DUPLICATE_FEEDBACK_MESSAGE, code="duplicate")
    notify([locked.placement.student], "FEEDBACK_ADDED", "Your mentor responded to your weekly check-in.",
           "/my/placement/")
    return feedback


@transaction.atomic
def complete(coordinator, placement):
    """AC8.4: coordinator completes an Active placement after a check-in; Completed is terminal."""
    _require(coordinator, "COORDINATOR")
    locked = Placement.objects.select_for_update().get(pk=placement.pk)
    if locked.state != Placement.State.ACTIVE:
        raise ValidationError(NOT_ACTIVE_MESSAGE, code="not_active")
    if not locked.checkins.exists():
        raise ValidationError(NEEDS_CHECKIN_MESSAGE, code="needs_checkin")
    locked.state = Placement.State.COMPLETED
    locked.completed_by = coordinator
    locked.completed_at = timezone.now()
    locked.save(update_fields=["state", "completed_by", "completed_at"])
    notify([locked.student], "PLACEMENT_COMPLETED", "Your placement was marked completed.", "/my/placement/")
    notify([locked.mentor], "PLACEMENT_COMPLETED", "A placement you mentor was marked completed.", "/mentor/checkins/")
    return locked
