"""Small display helpers for the templates (read-only; no queries, no business rules)."""

from datetime import date, datetime, timedelta

from django import template
from django.utils import timezone

from apps.core.rules import OVERDUE_AFTER_DAYS

register = template.Library()

APPLICATION_STEPS = ["SUBMITTED", "UNDER_REVIEW", "SHORTLISTED", "SELECTED"]
OPPORTUNITY_STEPS = ["DRAFT", "PENDING_REVIEW", "PUBLISHED", "CLOSED"]


@register.filter
def days_until(value):
    """Whole days from now until a datetime (0 if it has passed)."""
    if not value:
        return 0
    if isinstance(value, datetime):
        delta = value - timezone.now()
    else:
        delta = value - timezone.localdate()
    return max(0, delta.days)


@register.filter
def urgency(days):
    """'soon' (<=3 days), 'near' (<=10) or 'later', for the deadline bar colour."""
    days = int(days or 0)
    return "soon" if days <= 3 else "near" if days <= 10 else "later"


@register.filter
def pct_of(part, whole):
    """part / whole as a 0-100 integer, capped."""
    try:
        return max(0, min(100, round(100 * float(part) / float(whole))))
    except (TypeError, ValueError, ZeroDivisionError):
        return 0


@register.simple_tag
def placement_weeks(placement, checkins, this_week=None):
    """One entry per week of the placement: its Monday, and whether it is done, replied, missing or upcoming."""
    if not placement:
        return []
    by_week = {c.week_start: c for c in checkins}
    start = placement.start_date - timedelta(days=placement.start_date.weekday())
    end = placement.end_date
    if by_week:  # a check-in can fall outside the planned dates; widen the strip so every check-in shows
        start, end = min(start, min(by_week)), max(end, max(by_week))
    today_week = this_week or (timezone.localdate() - timedelta(days=timezone.localdate().weekday()))
    planned_first = placement.start_date - timedelta(days=placement.start_date.weekday())
    completed = getattr(placement, "state", None) == "COMPLETED"  # finished: no week is due any more
    if completed:  # weeks up to the completion week were required; later ones were not
        done_at = getattr(placement, "completed_at", None)
        done_day = timezone.localtime(done_at).date() if done_at else placement.end_date
        last_required = done_day - timedelta(days=done_day.weekday())
    weeks, monday, n = [], start, 1
    while monday <= end:
        c = by_week.get(monday)
        if c is not None:
            state = "replied" if getattr(c, "feedback", None) else "waiting"
        elif monday < planned_first or monday > placement.end_date:
            state = "outside"  # widened only to show a check-in; no check-in is required here
        elif completed:
            state = "nocheckin" if monday <= last_required else "outside"
        elif monday > today_week:
            state = "upcoming"
        elif monday == today_week:
            state = "due"
        elif monday + timedelta(days=OVERDUE_AFTER_DAYS) <= today_week:
            state = "missing"  # same rule as the coordinator's overdue list (apps/dashboard/queue.py)
        else:
            state = "grace"  # last week, not sent yet, still within the grace period
        weeks.append({"number": n, "monday": monday, "state": state, "is_now": monday == today_week and not completed})
        monday += timedelta(days=7)
        n += 1
    return weeks


@register.simple_tag
def steps(kind, current, events=None):
    """Labelled steps for a status tracker. Each: key, label, state (done/now/todo/stopped/skipped).

    With `events` (the application's status events), an earlier step the application never
    entered (e.g. Under review -> Selected without Shortlisted) is shown as skipped, not done.
    """
    out = _steps(kind, current)
    if events is not None:
        reached = {e.to_status for e in events} | {current}
        for i, s in enumerate(out):
            if i > 0 and s["state"] == "done" and s["key"] not in reached:
                s["state"] = "skipped"
    return out


def _steps(kind, current):
    keys = APPLICATION_STEPS if kind == "application" else OPPORTUNITY_STEPS
    labels = {"SUBMITTED": "Submitted", "UNDER_REVIEW": "Under review", "SHORTLISTED": "Shortlisted", "SELECTED": "Selected",
              "DRAFT": "Draft", "PENDING_REVIEW": "Pending review", "PUBLISHED": "Published", "CLOSED": "Closed"}
    stopped = {"DECLINED": ("UNDER_REVIEW", "Declined"), "RETURNED": ("PENDING_REVIEW", "Returned")}
    out = []
    if current in stopped:
        at, label = stopped[current]
        idx = keys.index(at)
        for i, k in enumerate(keys):
            if i < idx:
                out.append({"key": k, "label": labels[k], "state": "done"})
            elif i == idx:
                out.append({"key": current, "label": label, "state": "stopped"})
            else:
                out.append({"key": k, "label": labels[k], "state": "todo"})
        return out
    idx = keys.index(current) if current in keys else 0
    if idx == len(keys) - 1:  # final state (Selected / Closed): every step is complete
        return [{"key": k, "label": labels[k], "state": "done"} for k in keys]
    for i, k in enumerate(keys):
        out.append({"key": k, "label": labels[k], "state": "done" if i < idx else "now" if i == idx else "todo"})
    return out
