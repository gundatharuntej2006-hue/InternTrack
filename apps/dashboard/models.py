"""UA-2 D5: in-app Notification (FR10).

`message` holds only generic text ("Your application status changed") and
`url` is a link the recipient is already permitted to open. These two columns
replace UA-2's object_type/object_id pair because templates/dashboard/notices.html
renders `n.message` and `n.url` directly.
"""

from django.conf import settings
from django.db import models


class Notification(models.Model):
    class EventType(models.TextChoices):
        OPP_SUBMITTED = "OPP_SUBMITTED", "Opportunity submitted"
        OPP_PUBLISHED = "OPP_PUBLISHED", "Opportunity published"
        OPP_RETURNED = "OPP_RETURNED", "Opportunity returned"
        APP_SUBMITTED = "APP_SUBMITTED", "Application submitted"
        RECOMMENDATION_ADDED = "RECOMMENDATION_ADDED", "Recommendation added"
        STATUS_CHANGED = "STATUS_CHANGED", "Status changed"
        PLACEMENT_CREATED = "PLACEMENT_CREATED", "Placement created"
        FEEDBACK_ADDED = "FEEDBACK_ADDED", "Feedback added"

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    event_type = models.CharField(max_length=24, choices=EventType.choices)
    message = models.CharField(max_length=200)
    url = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["recipient", "read_at"], name="notice_recipient_read_idx")]

    def __str__(self):
        return f"{self.recipient_id}: {self.event_type}"
