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

    def test_missed_week_in_the_past(self):
        p = placement(MON, date(2026, 12, 20))
        weeks = placement_weeks(p, [], this_week=date(2026, 12, 21))
        self.assertEqual([w["state"] for w in weeks], ["missing", "missing"])
        self.assertFalse(any(w["is_now"] for w in weeks))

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

    def test_unknown_state_starts_at_first_step(self):
        self.assertEqual(self.states("opportunity", "DRAFT")[0], ("Draft", "now"))
