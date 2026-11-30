"""UA-2 D3: Application, append-only StatusEvent and advisory Recommendation."""

from django.conf import settings
from django.db import models

from apps.core.history import AppendOnlyModel


class Application(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        UNDER_REVIEW = "UNDER_REVIEW", "Under Review"
        SHORTLISTED = "SHORTLISTED", "Shortlisted"
        SELECTED = "SELECTED", "Selected"
        DECLINED = "DECLINED", "Declined"

    # Allowed coordinator moves (KAN-18 / RA-6). Selected and Declined are terminal.
    NEXT_STATUSES = {
        Status.SUBMITTED: [Status.UNDER_REVIEW],
        Status.UNDER_REVIEW: [Status.SHORTLISTED, Status.SELECTED, Status.DECLINED],
        Status.SHORTLISTED: [Status.SELECTED, Status.DECLINED],
    }

    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="applications")
    opportunity = models.ForeignKey(
        "opportunities.Opportunity", on_delete=models.PROTECT, related_name="applications",
    )
    statement = models.TextField(max_length=1000)
    eligibility_answers = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.SUBMITTED)
    public_next_step = models.TextField(blank=True, default="")
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-submitted_at", "id"]
        constraints = [
            models.UniqueConstraint(fields=["student", "opportunity"], name="one_application_per_student"),
        ]
        indexes = [models.Index(fields=["opportunity", "status"], name="app_opportunity_status_idx")]

    def __str__(self):
        return f"{self.student} -> {self.opportunity}"

    def allowed_next_statuses(self):
        return list(self.NEXT_STATUSES.get(self.status, []))


class StatusEvent(AppendOnlyModel):
    application = models.ForeignKey(Application, on_delete=models.PROTECT, related_name="events")
    from_status = models.CharField(max_length=20, blank=True, choices=Application.Status.choices)
    to_status = models.CharField(max_length=20, choices=Application.Status.choices)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    public_reason = models.TextField(max_length=500, blank=True)
    public_next_step = models.TextField(max_length=300, blank=True)
    internal_note = models.TextField(blank=True)  # never rendered for students
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.application_id}: {self.from_status or 'New'} -> {self.to_status}"

    @property
    def actor_role(self):
        return self.actor.get_role_display()


class Recommendation(models.Model):
    class Suggestion(models.TextChoices):
        SHORTLIST = "SHORTLIST", "Shortlist"
        SELECT = "SELECT", "Select"
        DECLINE = "DECLINE", "Decline"

    application = models.ForeignKey(Application, on_delete=models.PROTECT, related_name="recommendations")
    representative = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    suggestion = models.CharField(max_length=10, choices=Suggestion.choices)
    rationale = models.TextField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        get_latest_by = ["created_at", "id"]

    def __str__(self):
        return f"{self.application_id}: {self.suggestion}"
