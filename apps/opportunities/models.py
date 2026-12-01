"""UA-2 D2: Opportunity and its append-only OpportunityEvent history.

Field names match the contract used by `apps.opportunities.services` (RA-11).
Content columns allow blanks so partial drafts can be saved; completeness is
checked by the service when the draft is submitted for review.
"""

from django.conf import settings
from django.db import models
from django.db.models import F, Q

from apps.core.history import AppendOnlyModel


class Opportunity(models.Model):
    class State(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PENDING_REVIEW = "PENDING_REVIEW", "Pending Review"
        PUBLISHED = "PUBLISHED", "Published"
        RETURNED = "RETURNED", "Returned"
        CLOSED = "CLOSED", "Closed"

    class Mode(models.TextChoices):
        REMOTE = "REMOTE", "Remote"
        ONSITE = "ONSITE", "On-site"
        HYBRID = "HYBRID", "Hybrid"

    organization = models.ForeignKey(
        "accounts.Organization", on_delete=models.PROTECT, related_name="opportunities",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_opportunities",
    )
    mentor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name="mentored_opportunities",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT,
        related_name="approved_opportunities",
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    title = models.CharField(max_length=150)
    description = models.TextField(blank=True, default="")
    eligibility = models.TextField(blank=True, default="")
    mode = models.CharField(max_length=10, choices=Mode.choices, blank=True, default="")
    location = models.CharField(max_length=150, blank=True, default="")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    deadline = models.DateTimeField(null=True, blank=True)

    state = models.CharField(max_length=20, choices=State.choices, default=State.DRAFT)
    return_reason = models.TextField(blank=True, default="")
    closed_reason = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["deadline", "id"]
        verbose_name_plural = "opportunities"
        constraints = [
            models.CheckConstraint(
                name="opportunity_start_before_end",
                condition=Q(start_date__isnull=True) | Q(end_date__isnull=True)
                | Q(start_date__lte=F("end_date")),
            ),
        ]
        indexes = [models.Index(fields=["state", "deadline"], name="opp_state_deadline_idx")]

    def __str__(self):
        return self.title


class OpportunityEvent(AppendOnlyModel):
    """Retained review history; written in the same transaction as the state change."""

    opportunity = models.ForeignKey(Opportunity, on_delete=models.PROTECT, related_name="review_events")
    from_state = models.CharField(max_length=20, blank=True, choices=Opportunity.State.choices)
    to_state = models.CharField(max_length=20, choices=Opportunity.State.choices)
    actor = models.ForeignKey(  # null = system deadline closure
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
    )
    reason = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]

    def __str__(self):
        return f"{self.opportunity_id}: {self.from_state or 'New'} -> {self.to_state}"
