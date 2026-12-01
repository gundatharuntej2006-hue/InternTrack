"""FR6 confirmed status trail and FR7 selection -> placement + goals (DT-13)."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest import mock

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import close_old_connections
from django.test import TestCase, TransactionTestCase

from apps.accounts.models import User
from apps.core.testing import make_opportunity, make_world
from apps.dashboard.models import Notification
from apps.placements.models import LearningGoal, Placement

from . import services
from .models import Application, StatusEvent

GOALS = ["Build a cleaning pipeline", "Present weekly findings"]


def decide(w, app, status, **extra):
    kwargs = {"public_reason": f"Reason for {status}", "public_next_step": f"Next for {status}"}
    kwargs.update(extra)
    return services.decide(w.coordinator, app, new_status=status, **kwargs)


def ready_to_select(w, student=None, opportunity=None, recommend=True):
    """An Under Review application, optionally with an organization recommendation."""
    opportunity = opportunity or w.published
    app = services.apply(student or w.student, opportunity, statement="Keen")
    decide(w, app, "UNDER_REVIEW")
    if recommend:
        rep = opportunity.organization.members.filter(role="ORG_REP").first()
        services.recommend(rep, app, suggestion="SELECT", rationale="REC-RATIONALE-77")
    return app


class TransitionTests(TestCase):
    def setUp(self):
        self.w = make_world()
        self.app = services.apply(self.w.student, self.w.published, statement="Keen")

    def test_confirmed_change_records_event_and_notifies_student(self):
        with self.captureOnCommitCallbacks(execute=True):
            decide(self.w, self.app, "UNDER_REVIEW", internal_note="Check transcript")
        self.app.refresh_from_db()
        self.assertEqual((self.app.status, self.app.public_next_step), ("UNDER_REVIEW", "Next for UNDER_REVIEW"))
        event = self.app.events.last()
        self.assertEqual((event.from_status, event.to_status, event.actor, event.public_reason, event.internal_note),
                         ("SUBMITTED", "UNDER_REVIEW", self.w.coordinator, "Reason for UNDER_REVIEW",
                          "Check transcript"))
        notice = Notification.objects.get(recipient=self.w.student, event_type="STATUS_CHANGED")
        self.assertNotIn("Check transcript", notice.message)

    def test_invalid_transitions_change_nothing(self):
        cases = [("SUBMITTED", "SELECTED"), ("SUBMITTED", "DECLINED"), ("SUBMITTED", "SUBMITTED"),
                 ("SUBMITTED", "BOGUS")]
        for current, target in cases:
            with self.subTest(target=target), self.assertRaisesMessage(ValidationError,
                                                                       services.INVALID_TRANSITION_MESSAGE):
                decide(self.w, self.app, target, goals=GOALS)
        self.app.refresh_from_db()
        self.assertEqual(self.app.status, "SUBMITTED")
        self.assertEqual(self.app.events.count(), 1)
        self.assertFalse(Placement.objects.exists())

    def test_terminal_statuses_reject_every_change(self):
        decide(self.w, self.app, "UNDER_REVIEW")
        decide(self.w, self.app, "DECLINED")
        for target in ("UNDER_REVIEW", "SHORTLISTED", "SELECTED", "DECLINED"):
            with self.subTest(target=target), self.assertRaises(ValidationError):
                decide(self.w, self.app, target, goals=GOALS)
        self.assertEqual(self.app.events.count(), 3)

    def test_public_reason_and_next_step_required(self):
        for field in ("public_reason", "public_next_step"):
            with self.subTest(field=field), self.assertRaises(ValidationError) as ctx:
                decide(self.w, self.app, "UNDER_REVIEW", **{field: "   "})
            self.assertIn(field, ctx.exception.message_dict)
        self.assertEqual(self.app.events.count(), 1)

    def test_only_coordinator_can_decide(self):
        for actor in (self.w.student, self.w.rep):
            with self.subTest(role=actor.role), self.assertRaises(PermissionDenied):
                services.decide(actor, self.app, new_status="UNDER_REVIEW", public_reason="x", public_next_step="y")
        self.app.refresh_from_db()
        self.assertEqual(self.app.status, "SUBMITTED")

    def test_decline_without_recommendation_creates_no_placement(self):
        decide(self.w, self.app, "UNDER_REVIEW")
        decide(self.w, self.app, "DECLINED")
        self.app.refresh_from_db()
        self.assertEqual(self.app.status, "DECLINED")
        self.assertFalse(Placement.objects.exists())

    def test_shortlist_then_select(self):
        decide(self.w, self.app, "UNDER_REVIEW")
        services.recommend(self.w.rep, self.app, suggestion="SHORTLIST", rationale="Promising")
        decide(self.w, self.app, "SHORTLISTED")
        decide(self.w, self.app, "SELECTED", goals=GOALS)
        self.assertEqual(Placement.objects.get().application, self.app)
        self.assertEqual([e.to_status for e in self.app.events.all()],
                         ["SUBMITTED", "UNDER_REVIEW", "SHORTLISTED", "SELECTED"])


class SelectionTests(TestCase):
    def setUp(self):
        self.w = make_world()
        self.app = ready_to_select(self.w)

    def assert_nothing_selected(self):
        self.app.refresh_from_db()
        self.assertEqual(self.app.status, "UNDER_REVIEW")
        self.assertFalse(Placement.objects.exists())
        self.assertFalse(LearningGoal.objects.exists())
        self.assertFalse(StatusEvent.objects.filter(to_status="SELECTED").exists())

    def test_select_creates_one_placement_with_goals_and_mentor(self):
        with self.captureOnCommitCallbacks(execute=True):
            decide(self.w, self.app, "SELECTED", goals=["  Goal A ", "Goal B", "Goal C"])
        placement = Placement.objects.get()
        opp = self.w.published
        self.assertEqual((placement.application, placement.student, placement.mentor, placement.state),
                         (self.app, self.w.student, opp.mentor, "ACTIVE"))
        self.assertEqual((placement.start_date, placement.end_date), (opp.start_date, opp.end_date))
        self.assertEqual([(g.position, g.text) for g in placement.goals.all()],
                         [(1, "Goal A"), (2, "Goal B"), (3, "Goal C")])
        # UA-3 section 7: PLACEMENT_CREATED goes to the student and the mentor.
        self.assertEqual(set(Notification.objects.filter(event_type="PLACEMENT_CREATED")
                             .values_list("recipient", flat=True)), {self.w.student.pk, opp.mentor.pk})

    def test_two_goals_is_enough_and_blank_third_ignored(self):
        decide(self.w, self.app, "SELECTED", goals=GOALS + ["  "])
        self.assertEqual(LearningGoal.objects.count(), 2)

    def test_wrong_goal_count_rejected(self):
        for goals in ([], ["Only one"], ["One", "  "], ["1", "2", "3", "4"]):
            with self.subTest(goals=goals), self.assertRaisesMessage(ValidationError, services.GOAL_COUNT_MESSAGE):
                decide(self.w, self.app, "SELECTED", goals=goals)
        self.assert_nothing_selected()

    def test_select_requires_recommendation(self):
        app2 = ready_to_select(self.w, student=self.w.other_student, recommend=False)
        with self.assertRaisesMessage(ValidationError, services.RECOMMENDATION_REQUIRED_MESSAGE):
            decide(self.w, app2, "SELECTED", goals=GOALS)
        app2.refresh_from_db()
        self.assertEqual(app2.status, "UNDER_REVIEW")
        self.assertFalse(Placement.objects.exists())

    def test_inactive_or_foreign_mentor_rejected(self):
        User.objects.filter(pk=self.w.rep.pk).update(is_active=False)
        with self.assertRaisesMessage(ValidationError, services.NO_MENTOR_MESSAGE):
            decide(self.w, self.app, "SELECTED", goals=GOALS)
        User.objects.filter(pk=self.w.rep.pk).update(is_active=True, organization=self.w.other_org)
        with self.assertRaisesMessage(ValidationError, services.NO_MENTOR_MESSAGE):
            decide(self.w, self.app, "SELECTED", goals=GOALS)
        self.assert_nothing_selected()

    def test_duplicate_selection_rejected(self):
        decide(self.w, self.app, "SELECTED", goals=GOALS)
        with self.assertRaisesMessage(ValidationError, services.INVALID_TRANSITION_MESSAGE):
            decide(self.w, self.app, "SELECTED", goals=GOALS)
        self.assertEqual(Placement.objects.count(), 1)
        self.assertEqual(LearningGoal.objects.count(), 2)
        self.assertEqual(StatusEvent.objects.filter(to_status="SELECTED").count(), 1)

    def test_student_with_active_placement_cannot_be_selected_again(self):
        decide(self.w, self.app, "SELECTED", goals=GOALS)
        second = ready_to_select(self.w, opportunity=self.w.other_published)
        with self.assertRaisesMessage(ValidationError, services.ACTIVE_PLACEMENT_MESSAGE):
            decide(self.w, second, "SELECTED", goals=GOALS)
        second.refresh_from_db()
        self.assertEqual(second.status, "UNDER_REVIEW")
        self.assertEqual(Placement.objects.count(), 1)

    def test_failure_midway_rolls_everything_back(self):
        with self.captureOnCommitCallbacks(execute=True) as callbacks, \
                mock.patch.object(LearningGoal.objects, "bulk_create", side_effect=RuntimeError("disk full")), \
                self.assertRaises(RuntimeError):
            decide(self.w, self.app, "SELECTED", goals=GOALS)
        self.assertEqual(callbacks, [])
        self.assert_nothing_selected()
        self.assertFalse(Notification.objects.filter(event_type__in=["STATUS_CHANGED",
                                                                      "PLACEMENT_CREATED"]).exists())


class ConcurrentSelectionTests(TransactionTestCase):
    """AC7.2/AC7.3: racing selections never leave duplicate placements or partial events."""

    def race(self, *calls):
        barrier = Barrier(len(calls))

        def run(call):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                call()
                return "ok"
            except ValidationError:
                return "rejected"
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=len(calls)) as pool:
            return sorted(f.result() for f in [pool.submit(run, c) for c in calls])

    def test_same_application_selected_twice_at_once(self):
        w = make_world()
        app = ready_to_select(w)
        select = lambda: decide(w, app, "SELECTED", goals=GOALS)  # noqa: E731
        self.assertEqual(self.race(select, select), ["ok", "rejected"])
        self.assertEqual(Placement.objects.count(), 1)
        self.assertEqual(LearningGoal.objects.count(), 2)
        self.assertEqual(StatusEvent.objects.filter(to_status="SELECTED").count(), 1)

    def test_same_student_selected_for_two_opportunities_at_once(self):
        w = make_world()
        first = ready_to_select(w)
        second = ready_to_select(w, opportunity=w.other_published)
        self.assertEqual(self.race(lambda: decide(w, first, "SELECTED", goals=GOALS),
                                   lambda: decide(w, second, "SELECTED", goals=GOALS)), ["ok", "rejected"])
        self.assertEqual(Placement.objects.filter(student=w.student, state="ACTIVE").count(), 1)
        self.assertEqual(Application.objects.filter(status="SELECTED").count(), 1)


class DecisionPageTests(TestCase):
    def setUp(self):
        self.w = make_world()
        self.app = ready_to_select(self.w)
        self.url = f"/coordinator/applications/{self.app.pk}/decide/"
        self.client.force_login(self.w.coordinator)

    def post(self, **overrides):
        data = {"new_status": "SELECTED", "public_reason": "Strong fit for the role",
                "public_next_step": "Open your placement", "internal_note": "Beat 3 others on SQL",
                "goal_1": "Ship one dashboard", "goal_2": "Write a data dictionary", "goal_3": ""}
        data.update(overrides)
        return self.client.post(self.url, data, follow=True)

    def test_page_shows_recommendation_history_and_only_allowed_statuses(self):
        response = self.client.get(self.url)
        self.assertContains(response, "REC-RATIONALE-77")
        self.assertContains(response, "Reason for UNDER_REVIEW")
        choices = [value for value, _ in response.context["form"].fields["new_status"].choices if value]
        self.assertEqual(choices, ["SHORTLISTED", "SELECTED", "DECLINED"])

    def test_select_through_page_then_page_is_read_only(self):
        response = self.post()
        self.assertContains(response, "Placement and learning goals created.")
        self.assertContains(response, "Decision recorded")
        self.assertContains(response, "Write a data dictionary")
        self.assertContains(response, "Beat 3 others on SQL")  # coordinator may see internal notes
        self.assertIsNone(response.context["form"])
        self.assertEqual(Placement.objects.count(), 1)
        again = self.post()
        self.assertContains(again, services.DECIDED_MESSAGE)
        self.assertEqual(Placement.objects.count(), 1)

    def test_form_and_service_errors_are_shown(self):
        self.assertContains(self.post(goal_2=""), "A selection needs at least 2 learning goals.")
        self.assertContains(self.post(public_reason=""), "This field is required.")
        User.objects.filter(pk=self.w.rep.pk).update(is_active=False)
        self.assertContains(self.post(), services.NO_MENTOR_MESSAGE)
        self.app.refresh_from_db()
        self.assertEqual(self.app.status, "UNDER_REVIEW")
        self.assertFalse(Placement.objects.exists())

    def test_disallowed_status_posted_directly_is_rejected(self):
        submitted = services.apply(self.w.other_student, self.w.published, statement="Hi")
        response = self.client.post(f"/coordinator/applications/{submitted.pk}/decide/", {
            "new_status": "SELECTED", "public_reason": "x", "public_next_step": "y", "goal_1": "a", "goal_2": "b"})
        self.assertContains(response, "Select a valid choice.")
        submitted.refresh_from_db()
        self.assertEqual(submitted.status, "SUBMITTED")

    def test_non_coordinators_get_404_and_change_nothing(self):
        for user in (self.w.student, self.w.rep, self.w.other_rep):
            self.client.force_login(user)
            with self.subTest(role=user.role):
                self.assertEqual(self.client.get(self.url).status_code, 404)
                self.assertEqual(self.post().status_code, 404)
        self.app.refresh_from_db()
        self.assertEqual(self.app.status, "UNDER_REVIEW")
        self.assertFalse(Placement.objects.exists())

    def test_student_sees_public_trail_but_never_internal_note(self):
        self.post()
        self.client.force_login(self.w.student)
        response = self.client.get("/my/applications/")
        self.assertContains(response, "Strong fit for the role")
        self.assertContains(response, "Open your placement")
        self.assertNotContains(response, "Beat 3 others on SQL")
        self.assertNotContains(response, "REC-RATIONALE-77")  # nor the organization's recommendation rationale
