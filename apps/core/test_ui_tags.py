"""Tests for the display helpers in apps/core/templatetags/ui.py (placement week strip and status steps)."""

from datetime import date
from types import SimpleNamespace as NS

from django.test import SimpleTestCase

from apps.core.templatetags.ui import placement_weeks, steps

MON = date(2026, 12, 7)  # a Monday


def placement(start, end):
    return NS(start_date=start, end_date=end)


class PlacementWeeksTests(SimpleTestCase):
    def test_no_placement_gives_no_weeks(self):
        self.assertEqual(placement_weeks(None, []), [])

    def test_one_entry_per_week_with_states(self):
        p = placement(date(2026, 12, 2), date(2026, 12, 25))  # Wed 2 Dec .. Fri 25 Dec
        checkins = [NS(week_start=date(2026, 11, 30), feedback=NS(comment="ok")),
                    NS(week_start=MON, feedback=None)]
        weeks = placement_weeks(p, checkins, this_week=date(2026, 12, 14))
        self.assertEqual([w["monday"] for w in weeks],
                         [date(2026, 11, 30), MON, date(2026, 12, 14), date(2026, 12, 21)])
        self.assertEqual([w["state"] for w in weeks], ["replied", "waiting", "due", "upcoming"])
        self.assertEqual([w["number"] for w in weeks if w["is_now"]], [3])

    def test_unsent_past_weeks_split_into_overdue_and_grace(self):
        p = placement(MON, date(2026, 12, 20))
        weeks = placement_weeks(p, [], this_week=date(2026, 12, 21))
        self.assertEqual([w["state"] for w in weeks], ["missing", "grace"])
        self.assertFalse(any(w["is_now"] for w in weeks))

    def test_overdue_boundary_matches_coordinator_rule(self):
        """A week becomes overdue 14 days after its Monday (apps/dashboard/queue.py), not before."""
        from apps.dashboard.queue import missing_weeks
        p = placement(MON, date(2026, 12, 13))  # one week
        for this_week, expected in [(date(2026, 12, 14), "grace"),   # 7 days on: still within grace
                                    (date(2026, 12, 21), "missing")]:  # 14 days on: overdue
            with self.subTest(this_week=this_week):
                self.assertEqual(placement_weeks(p, [], this_week=this_week)[0]["state"], expected)
        # the coordinator's rule agrees at the same boundary (last grace day is Sunday 20 Dec)
        self.assertEqual(missing_weeks(p, date(2026, 12, 20), set()), [])
        self.assertEqual(missing_weeks(p, date(2026, 12, 21), set()), [MON])

    def test_widened_weeks_without_checkin_are_not_required(self):
        p = placement(date(2026, 12, 21), date(2027, 1, 3))
        weeks = placement_weeks(p, [NS(week_start=MON, feedback=None)], this_week=date(2027, 1, 4))
        self.assertEqual([w["state"] for w in weeks], ["waiting", "outside", "missing", "grace"])
        weeks = placement_weeks(p, [NS(week_start=date(2026, 11, 30), feedback=None)], this_week=MON)
        self.assertEqual([w["state"] for w in weeks], ["waiting", "outside", "outside", "upcoming", "upcoming"])

    def test_checkin_before_planned_start_is_still_shown(self):
        """Demo journey: the student checks in this week although the placement starts later."""
        p = placement(date(2027, 1, 4), date(2027, 1, 17))
        checkin = NS(week_start=MON, feedback=NS(comment="Good start"))
        weeks = placement_weeks(p, [checkin], this_week=MON)
        self.assertEqual(weeks[0]["monday"], MON)
        self.assertEqual(weeks[0]["state"], "replied")
        self.assertTrue(weeks[0]["is_now"])
        self.assertEqual(weeks[-1]["monday"], date(2027, 1, 11))
        self.assertEqual(sum(w["state"] in ("replied", "waiting") for w in weeks), 1)

    def test_checkin_without_feedback_attribute_counts_as_waiting(self):
        p = placement(MON, date(2026, 12, 13))
        weeks = placement_weeks(p, [NS(week_start=MON)], this_week=MON)
        self.assertEqual(weeks[0]["state"], "waiting")

    def test_completed_placement_has_no_current_or_upcoming_weeks(self):
        p = NS(start_date=MON, end_date=date(2026, 12, 27), state="COMPLETED", completed_at=None)
        weeks = placement_weeks(p, [NS(week_start=MON, feedback=NS(comment="ok"))], this_week=date(2026, 12, 14))
        self.assertEqual([w["state"] for w in weeks], ["replied", "nocheckin", "nocheckin"])
        self.assertFalse(any(w["is_now"] for w in weeks))

    def test_completed_early_marks_later_planned_weeks_not_required(self):
        from datetime import datetime, timezone as tz
        done = datetime(2026, 12, 15, 6, 0, tzinfo=tz.utc)  # Tue 15 Dec IST: week of 14 Dec
        p = NS(start_date=MON, end_date=date(2026, 12, 27), state="COMPLETED", completed_at=done)
        weeks = placement_weeks(p, [], this_week=date(2027, 1, 4))
        self.assertEqual([w["state"] for w in weeks], ["nocheckin", "nocheckin", "outside"])


class StepsTests(SimpleTestCase):
    def states(self, kind, current):
        return [(s["label"], s["state"]) for s in steps(kind, current)]

    def test_application_in_progress(self):
        self.assertEqual(self.states("application", "SHORTLISTED"), [
            ("Submitted", "done"), ("Under review", "done"), ("Shortlisted", "now"), ("Selected", "todo")])

    def test_final_states_complete_every_step(self):
        self.assertTrue(all(s == "done" for _, s in self.states("application", "SELECTED")))
        self.assertTrue(all(s == "done" for _, s in self.states("opportunity", "CLOSED")))

    def test_declined_stops_at_review(self):
        self.assertEqual(self.states("application", "DECLINED"), [
            ("Submitted", "done"), ("Declined", "stopped"), ("Shortlisted", "todo"), ("Selected", "todo")])

    def test_returned_opportunity_stops_at_pending_review(self):
        self.assertEqual(self.states("opportunity", "RETURNED"), [
            ("Draft", "done"), ("Returned", "stopped"), ("Published", "todo"), ("Closed", "todo")])

    def test_selected_without_shortlist_marks_shortlist_skipped(self):
        events = [NS(to_status="SUBMITTED"), NS(to_status="UNDER_REVIEW"), NS(to_status="SELECTED")]
        self.assertEqual([(s["label"], s["state"]) for s in steps("application", "SELECTED", events)], [
            ("Submitted", "done"), ("Under review", "done"), ("Shortlisted", "skipped"), ("Selected", "done")])

    def test_selected_through_every_stage_is_all_done(self):
        events = [NS(to_status=s) for s in ("SUBMITTED", "UNDER_REVIEW", "SHORTLISTED", "SELECTED")]
        self.assertTrue(all(s["state"] == "done" for s in steps("application", "SELECTED", events)))

    def test_shortlisted_straight_from_submitted_skips_review(self):
        events = [NS(to_status="SUBMITTED"), NS(to_status="SHORTLISTED")]
        self.assertEqual([s["state"] for s in steps("application", "SHORTLISTED", events)],
                         ["done", "skipped", "now", "todo"])

    def test_unknown_state_starts_at_first_step(self):
        self.assertEqual(self.states("opportunity", "DRAFT")[0], ("Draft", "now"))
