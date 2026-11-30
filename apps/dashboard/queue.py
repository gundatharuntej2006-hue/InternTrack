"""Coordinator needs-action queue (FR9 basic pending list, Must).

Overdue rule (AC9.3, demo setting): the check-in for a week (Monday-Sunday,
project timezone) becomes overdue seven days after that week ends, i.e. on
the second Monday after the week started.
"""

from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from apps.applications.models import Application
from apps.applications.services import OPEN_STATUSES
from apps.opportunities.models import Opportunity
from apps.placements.models import Placement

OVERDUE_AFTER_DAYS = 14  # 7-day week + 7-day grace


def monday(day):
    return day - timedelta(days=day.weekday())


def missing_weeks(placement, today, submitted_weeks):
    """Weeks of this placement whose check-in is overdue on `today`."""
    first = monday(placement.start_date)
    last_due = monday(min(placement.end_date, today - timedelta(days=OVERDUE_AFTER_DAYS)))
    if today - timedelta(days=OVERDUE_AFTER_DAYS) < first:
        return []
    weeks, week = [], first
    while week <= last_due:
        if week not in submitted_weeks:
            weeks.append(week)
        week += timedelta(weeks=1)
    return weeks


def overdue_placements(today=None):
    today = today or timezone.localdate()
    result = []
    for placement in Placement.objects.filter(state=Placement.State.ACTIVE).prefetch_related("checkins"):
        weeks = missing_weeks(placement, today, {c.week_start for c in placement.checkins.all()})
        if weeks:
            result.append((placement, weeks))
    return result


def build_queue(today=None):
    pending_opps = Opportunity.objects.filter(state=Opportunity.State.PENDING_REVIEW).select_related("organization")
    open_apps = Application.objects.filter(status__in=OPEN_STATUSES).select_related("student", "opportunity")
    overdue = overdue_placements(today)
    items = [{"kind": "Opportunity review", "label": f"{o.title} ({o.organization.name})",
              "since": o.updated_at, "url": reverse("opportunities:review_list")} for o in pending_opps]
    items += [{"kind": f"Application: {a.get_status_display()}", "label": f"{a.student.name}: {a.opportunity.title}",
               "since": a.updated_at, "url": reverse("applications:decide", args=[a.pk])} for a in open_apps]
    items.sort(key=lambda item: item["since"])
    counts = {"pending_opportunities": len(pending_opps), "pending_decisions": len(open_apps),
              "overdue_checkins": len(overdue)}
    return counts, items
