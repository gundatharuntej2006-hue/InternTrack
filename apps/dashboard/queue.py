"""Coordinator needs-action queue (FR9 basic pending list, Must).

Overdue rule (AC9.3, demo setting): the check-in for a week (Monday-Sunday,
project timezone) becomes overdue seven days after that week ends, i.e. on
the second Monday after the week started.
"""

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings

from django.urls import reverse

from apps.applications.models import Application
from apps.applications.services import OPEN_STATUSES
from apps.opportunities.models import Opportunity
from apps.placements.models import Placement
from apps.placements.services import project_today
from apps.placements.services import week_start as monday

from apps.core.rules import OVERDUE_AFTER_DAYS  # defined in core so template tags and tools can use it without importing models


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
    """[(placement, [overdue week starts])] for Active placements, judged on the IST calendar date."""
    today = today or project_today()
    result = []
    active = Placement.objects.filter(state=Placement.State.ACTIVE).select_related("student")
    for placement in active.prefetch_related("checkins"):
        weeks = missing_weeks(placement, today, {c.week_start for c in placement.checkins.all()})
        if weeks:
            result.append((placement, weeks))
    return result


def overdue_since(week):
    """Moment (IST midnight) the check-in for `week` became overdue."""
    return datetime.combine(week + timedelta(days=OVERDUE_AFTER_DAYS), time.min,
                            tzinfo=ZoneInfo(settings.DISPLAY_TIME_ZONE))


def build_queue(today=None):
    pending_opps = Opportunity.objects.filter(state=Opportunity.State.PENDING_REVIEW).select_related("organization")
    open_apps = Application.objects.filter(status__in=OPEN_STATUSES).select_related("student", "opportunity")
    overdue = overdue_placements(today)
    items = [{"kind": "Opportunity review", "label": f"{o.title} ({o.organization.name})",
              "since": o.updated_at, "url": reverse("opportunities:review_list")} for o in pending_opps]
    items += [{"kind": f"Application: {a.get_status_display()}", "label": f"{a.student.name}: {a.opportunity.title}",
               "since": a.updated_at, "url": reverse("applications:decide", args=[a.pk])} for a in open_apps]
    items += [{"kind": "Overdue check-in", "label": f"{p.student.name}: {len(weeks)} week(s) missing",
               "since": overdue_since(weeks[0]), "url": reverse("placements:detail", args=[p.pk])}
              for p, weeks in overdue]
    items.sort(key=lambda item: item["since"])
    counts = {"pending_opportunities": len(pending_opps), "pending_decisions": len(open_apps),
              "overdue_checkins": len(overdue)}
    return counts, items
