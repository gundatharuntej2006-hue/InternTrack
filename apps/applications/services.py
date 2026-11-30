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
