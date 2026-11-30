"""FR4 apply-once and FR5 organization recommendation.

apply() locks the opportunity row (the same lock Kunal's opportunity services
take), so a coordinator close / deadline check and concurrent applications by
the same student are serialized. The (student, opportunity) unique constraint
is the final backstop.
"""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction

from apps.dashboard.services import notify
from apps.opportunities import services as opportunity_services
from apps.opportunities.models import Opportunity

from .models import Application, Recommendation, StatusEvent

DEFAULT_NEXT_STEP = {
    Application.Status.SUBMITTED: "Application received. Wait for coordinator review.",
    Application.Status.UNDER_REVIEW: "Your application is being reviewed. No action is required now.",
    Application.Status.SHORTLISTED: "You have been shortlisted. Follow the coordinator's next-step instructions.",
    Application.Status.SELECTED: "Selection confirmed. Open your placement and review your learning goals.",
    Application.Status.DECLINED: "You were not selected for this opportunity. You may review other open opportunities.",
}
CLOSED_MESSAGE = "The deadline has passed. Applications are closed."
ALREADY_APPLIED_MESSAGE = "You have already applied to this opportunity."
DECIDED_MESSAGE = "This application was already decided."
OPEN_STATUSES = (Application.Status.SUBMITTED, Application.Status.UNDER_REVIEW, Application.Status.SHORTLISTED)


class AlreadyApplied(ValidationError):
    def __init__(self, application):
        super().__init__(ALREADY_APPLIED_MESSAGE, code="already_applied")
        self.application = application


def _require(actor, role):
    if not (getattr(actor, "is_authenticated", False) and actor.is_active and actor.role == role):
        raise PermissionDenied("This action is not permitted for this account.")


@transaction.atomic
def apply(student, opportunity, *, statement, eligibility_answers=None, now=None):
    _require(student, "STUDENT")
    if not isinstance(statement, str) or not statement.strip():
        raise ValidationError({"statement": "Explain why you are interested."})
    locked = Opportunity.objects.select_for_update().get(pk=opportunity.pk)
    try:
        opportunity_services.require_open_for_application(locked, now=now)
    except ValidationError:
        raise ValidationError(CLOSED_MESSAGE, code="closed")

    existing = Application.objects.filter(student=student, opportunity=locked).first()
    if existing:
        raise AlreadyApplied(existing)
    next_step = DEFAULT_NEXT_STEP[Application.Status.SUBMITTED]
    try:
        with transaction.atomic():
            application = Application.objects.create(
                student=student, opportunity=locked, statement=statement.strip(),
                eligibility_answers=eligibility_answers or {}, public_next_step=next_step,
            )
    except IntegrityError:
        raise AlreadyApplied(Application.objects.get(student=student, opportunity=locked))
    StatusEvent.objects.create(
        application=application, from_status="", to_status=Application.Status.SUBMITTED, actor=student,
        public_reason="Application received.", public_next_step=next_step,
    )
    reps = locked.organization.members.filter(role="ORG_REP", is_active=True)
    notify(reps, "APP_SUBMITTED", "A new application was received.",
           f"/org/opportunities/{locked.pk}/applicants/")
    return application


@transaction.atomic
def recommend(representative, application, *, suggestion, rationale):
    """Advice only: never changes Application.status or creates a placement (AC5.3)."""
    _require(representative, "ORG_REP")
    current = (Application.objects.select_for_update().select_related("opportunity")
               .get(pk=application.pk))
    if current.opportunity.organization_id != representative.organization_id:
        raise PermissionDenied("This application belongs to another organization.")
    if current.status not in OPEN_STATUSES:
        raise ValidationError(DECIDED_MESSAGE)
    if suggestion not in Recommendation.Suggestion.values:
        raise ValidationError({"suggestion": "Choose Shortlist, Select or Decline."})
    if not isinstance(rationale, str) or not rationale.strip():
        raise ValidationError({"rationale": "Explain your recommendation."})
    recommendation = Recommendation.objects.create(
        application=current, representative=representative, suggestion=suggestion, rationale=rationale.strip(),
    )
    from apps.accounts.models import User
    notify(User.objects.filter(role="COORDINATOR", is_active=True), "RECOMMENDATION_ADDED",
           "A recommendation is waiting for your decision.", f"/coordinator/applications/{current.pk}/decide/")
    return recommendation


# --- FR6 confirmed status trail / FR7 selection -> placement + goals -----------

INVALID_TRANSITION_MESSAGE = "This status change is not allowed from the current status."
RECOMMENDATION_REQUIRED_MESSAGE = "An organization recommendation is required before selecting."
NO_MENTOR_MESSAGE = "No valid mentor is set on this opportunity. Ask the organization to add one before selecting."
GOAL_COUNT_MESSAGE = "A selection needs 2 or 3 learning goals."
ACTIVE_PLACEMENT_MESSAGE = "This student already has an active placement."


def _clean_goals(goals):
    cleaned = [g.strip() for g in goals if isinstance(g, str) and g.strip()]
    if not 2 <= len(cleaned) <= 3:
        raise ValidationError(GOAL_COUNT_MESSAGE, code="goal_count")
    if any(len(g) > 200 for g in cleaned):
        raise ValidationError("Each learning goal must be 200 characters or fewer.", code="goal_length")
    return cleaned


def _valid_mentor(opportunity):
    mentor = opportunity.mentor
    if (mentor is None or not mentor.is_active or mentor.role != "ORG_REP"
            or mentor.organization_id != opportunity.organization_id):
        raise ValidationError(NO_MENTOR_MESSAGE, code="no_mentor")
    return mentor


@transaction.atomic
def decide(coordinator, application, *, new_status, public_reason, public_next_step, internal_note="", goals=()):
    """Coordinator-confirmed status change (AC6.1-6.5) and, on Selected, the placement (AC7.1-7.4).

    Status, StatusEvent, Placement and goals commit together or not at all.
    Concurrency: the application row lock serializes decisions on one application
    (a second Select sees a terminal status); the student row lock serializes
    selections of the same student across opportunities; the partial unique
    index on active placements is the final backstop.
    """
    from apps.accounts.models import User
    from apps.placements.models import LearningGoal, Placement

    _require(coordinator, "COORDINATOR")
    current = (Application.objects.select_for_update(of=("self",))
               .select_related("opportunity__mentor", "opportunity__organization").get(pk=application.pk))
    if new_status not in current.allowed_next_statuses():
        raise ValidationError({"new_status": INVALID_TRANSITION_MESSAGE})
    errors = {}
    if not isinstance(public_reason, str) or not public_reason.strip():
        errors["public_reason"] = "Give a reason the student will see."
    if not isinstance(public_next_step, str) or not public_next_step.strip():
        errors["public_next_step"] = "Tell the student what happens next."
    if errors:
        raise ValidationError(errors)

    placement = None
    if new_status == Application.Status.SELECTED:
        cleaned_goals = _clean_goals(goals)
        if not current.recommendations.exists():
            raise ValidationError(RECOMMENDATION_REQUIRED_MESSAGE, code="recommendation_required")
        mentor = _valid_mentor(current.opportunity)
        User.objects.select_for_update().filter(pk=current.student_id).get()
        if Placement.objects.filter(student_id=current.student_id, state=Placement.State.ACTIVE).exists():
            raise ValidationError(ACTIVE_PLACEMENT_MESSAGE, code="active_placement")
        try:
            with transaction.atomic():
                placement = Placement.objects.create(
                    application=current, student_id=current.student_id, mentor=mentor,
                    start_date=current.opportunity.start_date, end_date=current.opportunity.end_date,
                )
        except IntegrityError:
            raise ValidationError(ACTIVE_PLACEMENT_MESSAGE, code="active_placement")
        LearningGoal.objects.bulk_create(
            LearningGoal(placement=placement, position=i, text=text) for i, text in enumerate(cleaned_goals, 1)
        )

    previous = current.status
    current.status = new_status
    current.public_next_step = public_next_step.strip()
    current.save(update_fields=["status", "public_next_step", "updated_at"])
    StatusEvent.objects.create(
        application=current, from_status=previous, to_status=new_status, actor=coordinator,
        public_reason=public_reason.strip(), public_next_step=public_next_step.strip(),
        internal_note=(internal_note or "").strip(),
    )
    # Notices follow UA-3 section 7. Text is generic: never the reason or the internal note (AC10.2).
    notify([current.student], "STATUS_CHANGED", "Your application status changed.", "/my/applications/")
    if placement:
        notify([current.student], "PLACEMENT_CREATED", "A placement has been created.", "/my/placement/")
        notify([placement.mentor], "PLACEMENT_CREATED", "A placement has been created.", "/mentor/checkins/")
    return current
