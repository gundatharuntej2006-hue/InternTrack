"""In-app notices (FR10). Created only after the surrounding transaction commits
(AC10.2: rolled-back actions produce no notice). Text stays generic."""

from django.db import transaction

from .models import Notification


def notify(recipients, event_type, message, url=""):
    recipients = [r for r in recipients if r is not None]

    def create():
        Notification.objects.bulk_create(
            Notification(recipient=r, event_type=event_type, message=message, url=url) for r in recipients
        )

    transaction.on_commit(create)


def unread_count(user):
    return Notification.objects.filter(recipient=user, read_at__isnull=True).count()
