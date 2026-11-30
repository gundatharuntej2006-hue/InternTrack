"""FR8 check-in / mentor feedback / completion (DT-14) and FR9 overdue rule (DT-15)."""

from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone as dt_timezone
from threading import Barrier
from unittest import mock

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import close_old_connections
from django.test import TestCase, TransactionTestCase, override_settings

from apps.core.testing import make_placement, make_world
from apps.dashboard import queue
from apps.dashboard.models import Notification

from . import services
from .models import CheckIn, Feedback, Placement

MONDAY = date(2027, 1, 4)


def checkin(student, placement, today=MONDAY, **extra):
    data = {"goal_id": placement.goals.first().pk, "accomplishment": "Cleaned 2 tables", "next_step": "Chart it"}
    data.update(extra)
    return services.submit_checkin(student, today=today, **data)


class CheckInServiceTests(TestCase):
    def setUp(self):
        self.w = make_world()
        self.placement = make_placement(self.w)

    def test_checkin_recorded_for_monday_of_week(self):
        before = Notification.objects.count()
        with self.captureOnCommitCallbacks(execute=True):
            note = checkin(self.w.student, self.placement, today=date(2027, 1, 7), blocker="  VPN  ")
        self.assertEqual((note.week_start, note.blocker, note.goal.placement), (MONDAY, "VPN", self.placement))
        self.assertEqual(Notification.objects.count(), before)  # check-ins send no notice (UA-3 section 7)

    def test_one_checkin_per_week(self):
        checkin(self.w.student, self.placement, today=MONDAY)
        with self.assertRaisesMessage(ValidationError, services.DUPLICATE_CHECKIN_MESSAGE):
            checkin(self.w.student, self.placement, today=date(2027, 1, 10))  # Sunday, same week
        checkin(self.w.student, self.placement, today=date(2027, 1, 11))  # next Monday is a new week
        self.assertEqual(CheckIn.objects.count(), 2)

    def test_goal_of_another_placement_rejected(self):
        other = make_placement(self.w, student=self.w.other_student, opportunity=self.w.other_published)
        with self.assertRaises(ValidationError) as ctx:
            checkin(self.w.student, self.placement, goal_id=other.goals.first().pk)
        self.assertEqual(ctx.exception.message_dict["goal"], [services.GOAL_NOT_OURS_MESSAGE])
        for bad in ("", "abc", None, 999999):
            with self.subTest(goal_id=bad), self.assertRaises(ValidationError):
                checkin(self.w.student, self.placement, goal_id=bad)
        self.assertFalse(CheckIn.objects.exists())

    def test_blank_fields_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            checkin(self.w.student, self.placement, accomplishment=" ", next_step="")
        self.assertEqual(set(ctx.exception.message_dict), {"accomplishment", "next_step"})

    def test_no_or_completed_placement_rejected(self):
        with self.assertRaisesMessage(ValidationError, services.NO_ACTIVE_PLACEMENT_MESSAGE):
            services.submit_checkin(self.w.other_student, goal_id=1, accomplishment="x", next_step="y")
        checkin(self.w.student, self.placement)
        services.complete(self.w.coordinator, self.placement)
        with self.assertRaisesMessage(ValidationError, services.NO_ACTIVE_PLACEMENT_MESSAGE):
            checkin(self.w.student, self.placement, today=date(2027, 1, 11))
        self.assertEqual(CheckIn.objects.count(), 1)

    def test_only_students_submit(self):
        with self.assertRaises(PermissionDenied):
            checkin(self.w.rep, self.placement)


class FeedbackAndCompletionTests(TestCase):
    def setUp(self):
        self.w = make_world()
        self.placement = make_placement(self.w)
        self.note = checkin(self.w.student, self.placement)

    def test_assigned_mentor_responds_once_and_student_notified(self):
        with self.captureOnCommitCallbacks(execute=True):
            services.give_feedback(self.w.rep, self.note, comment=" Nice work ")
        self.assertEqual(Notification.objects.get(event_type="FEEDBACK_ADDED").message,
                         "Your mentor replied to your check-in.")
        self.assertEqual(Feedback.objects.get().comment, "Nice work")
        self.assertTrue(Notification.objects.filter(recipient=self.w.student, event_type="FEEDBACK_ADDED").exists())
        with self.assertRaisesMessage(ValidationError, services.DUPLICATE_FEEDBACK_MESSAGE):
            services.give_feedback(self.w.rep, self.note, comment="Again")
        self.assertEqual(Feedback.objects.count(), 1)

    def test_unassigned_users_cannot_respond(self):
        # rep2 is in the same organization but is not the assigned mentor.
        for actor in (self.w.rep2, self.w.other_rep):
            with self.subTest(actor=actor.email), self.assertRaises(PermissionDenied):
                services.give_feedback(actor, self.note, comment="Hi")
        for actor in (self.w.student, self.w.coordinator):
            with self.subTest(actor=actor.email), self.assertRaises(PermissionDenied):
                services.give_feedback(actor, self.note, comment="Hi")
        with self.assertRaises(ValidationError):
            services.give_feedback(self.w.rep, self.note, comment="  ")
        self.assertFalse(Feedback.objects.exists())

    def test_complete_needs_checkin_and_is_terminal(self):
        other = make_placement(self.w, student=self.w.other_student, opportunity=self.w.other_published)
        with self.assertRaisesMessage(ValidationError, services.NEEDS_CHECKIN_MESSAGE):
            services.complete(self.w.coordinator, other)
        with self.assertRaises(PermissionDenied):
            services.complete(self.w.rep, self.placement)
        before = Notification.objects.count()
        with self.captureOnCommitCallbacks(execute=True):
            done = services.complete(self.w.coordinator, self.placement)
        self.assertEqual((done.state, done.completed_by), ("COMPLETED", self.w.coordinator))
        self.assertIsNotNone(done.completed_at)
        self.assertEqual(Notification.objects.count(), before)  # completion sends no notice (UA-3 section 7)
        with self.assertRaisesMessage(ValidationError, services.NOT_ACTIVE_MESSAGE):
            services.complete(self.w.coordinator, self.placement)


class ConcurrentCheckInTests(TransactionTestCase):
    def test_double_submit_same_week_creates_one(self):
        w = make_world()
        placement = make_placement(w)
        barrier = Barrier(2)

        def attempt():
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                checkin(w.student, placement)
                return "ok"
            except ValidationError:
                return "rejected"
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = sorted(f.result() for f in [pool.submit(attempt), pool.submit(attempt)])
        self.assertEqual(results, ["ok", "rejected"])
        self.assertEqual(CheckIn.objects.count(), 1)


class OverdueRuleTests(TestCase):
    """AC9.3: overdue only after 7 days following the week's end (Sunday), IST calendar."""

    def setUp(self):
        self.w = make_world()
        self.placement = make_placement(self.w)
        Placement.objects.filter(pk=self.placement.pk).update(start_date=MONDAY, end_date=date(2027, 1, 20))

    def overdue(self, today):
        return dict((p.pk, weeks) for p, weeks in queue.overdue_placements(today))

    def test_exact_boundary(self):
        self.assertEqual(self.overdue(date(2027, 1, 17)), {})  # Sunday: 13 days after week start
        self.assertEqual(self.overdue(date(2027, 1, 18)), {self.placement.pk: [MONDAY]})  # day 14

    def test_submitted_week_not_overdue_and_before_start_empty(self):
        self.assertEqual(self.overdue(date(2026, 12, 1)), {})
        checkin(self.w.student, self.placement, today=MONDAY)
        self.assertEqual(self.overdue(date(2027, 1, 18)), {})
        self.assertEqual(self.overdue(date(2027, 1, 25)), {self.placement.pk: [date(2027, 1, 11)]})

    def test_weeks_stop_at_end_date_and_completed_excluded(self):
        self.assertEqual(self.overdue(date(2027, 6, 1))[self.placement.pk],
                         [MONDAY, date(2027, 1, 11), date(2027, 1, 18)])
        checkin(self.w.student, self.placement, today=MONDAY)
        services.complete(self.w.coordinator, self.placement)
        self.assertEqual(self.overdue(date(2027, 6, 1)), {})

    def test_today_is_the_ist_date_not_utc(self):
        # 2027-01-17 18:00 UTC = Sunday 23:30 IST (not overdue); 19:00 UTC = Monday 00:30 IST (overdue).
        for utc_hour, expected in ((18, {}), (19, {self.placement.pk: [MONDAY]})):
            now = datetime(2027, 1, 17, utc_hour, 0, tzinfo=dt_timezone.utc)
            with self.subTest(utc_hour=utc_hour), mock.patch("django.utils.timezone.now", return_value=now):
                self.assertEqual(self.overdue(None), expected)

    def test_queue_and_list_show_overdue(self):
        with mock.patch.object(queue, "project_today", return_value=date(2027, 1, 18)):
            counts, items = queue.build_queue()
            self.assertEqual(counts["overdue_checkins"], 1)
            self.assertIn("Overdue check-in", [i["kind"] for i in items])
            self.client.force_login(self.w.coordinator)
            response = self.client.get("/coordinator/placements/?overdue=1")
        self.assertContains(response, "status--overdue")
        self.assertContains(response, self.w.student.name)

    def test_zero_items(self):
        Placement.objects.update(state="COMPLETED")
        counts, items = queue.build_queue(today=date(2027, 6, 1))
        self.assertEqual(counts["overdue_checkins"], 0)


class PlacementPageTests(TestCase):
    def setUp(self):
        self.w = make_world()
        self.placement = make_placement(self.w)

    def test_student_sees_placement_and_submits_checkin(self):
        self.client.force_login(self.w.student)
        page = self.client.get("/my/placement/")
        self.assertContains(page, "Clean the survey data")
        self.assertContains(page, self.w.rep.name)
        goal = self.placement.goals.first()
        response = self.client.post("/my/placement/checkin/", {
            "goal": goal.pk, "accomplishment": "Did the thing", "blocker": "", "next_step": "Next thing"},
            follow=True)
        self.assertContains(response, "Check-in sent to your mentor.")
        self.assertContains(response, "is already submitted")
        self.assertContains(response, "Waiting for mentor")
        again = self.client.get("/my/placement/checkin/", follow=True)
        self.assertContains(again, services.DUPLICATE_CHECKIN_MESSAGE)

    def test_checkin_with_foreign_goal_rejected_by_form(self):
        other = make_placement(self.w, student=self.w.other_student, opportunity=self.w.other_published)
        self.client.force_login(self.w.student)
        response = self.client.post("/my/placement/checkin/", {
            "goal": other.goals.first().pk, "accomplishment": "x", "next_step": "y"})
        self.assertContains(response, "Select a valid choice.")
        self.assertFalse(CheckIn.objects.exists())

    def test_student_without_placement(self):
        self.client.force_login(self.w.other_student)
        self.assertContains(self.client.get("/my/placement/"), "You do not have a placement yet.")
        response = self.client.get("/my/placement/checkin/", follow=True)
        self.assertContains(response, services.NO_ACTIVE_PLACEMENT_MESSAGE)

    def test_mentor_sees_only_assigned_and_responds(self):
        note = checkin(self.w.student, self.placement)
        self.client.force_login(self.w.rep2)  # same organization, not the mentor
        self.assertContains(self.client.get("/mentor/checkins/"), "No check-ins waiting for your reply.")
        self.assertEqual(self.client.post(f"/mentor/checkins/{note.pk}/feedback/", {"comment": "Hi"}).status_code,
                         404)
        self.client.force_login(self.w.rep)
        self.assertContains(self.client.get("/mentor/checkins/"), "Cleaned 2 tables")
        response = self.client.post(f"/mentor/checkins/{note.pk}/feedback/", {"comment": "Great start"}, follow=True)
        self.assertContains(response, "Feedback sent to")
        self.assertContains(response, "Your feedback")
        self.client.force_login(self.w.student)
        self.assertContains(self.client.get("/my/placement/"), "Great start")

    def test_blank_feedback_flashes_error(self):
        note = checkin(self.w.student, self.placement)
        self.client.force_login(self.w.rep)
        response = self.client.post(f"/mentor/checkins/{note.pk}/feedback/", {"comment": ""}, follow=True)
        self.assertContains(response, "This field is required.")
        self.assertFalse(Feedback.objects.exists())

    def test_coordinator_completes_from_list(self):
        checkin(self.w.student, self.placement)
        self.client.force_login(self.w.coordinator)
        self.assertContains(self.client.get("/coordinator/placements/"), "Mark completed")
        response = self.client.post(f"/coordinator/placements/{self.placement.pk}/complete/", follow=True)
        self.assertContains(response, "marked completed")
        self.client.force_login(self.w.student)
        self.assertContains(self.client.get("/my/placement/"), "This placement is completed.")

    def test_role_boundaries_are_404(self):
        cases = [(self.w.rep, "/my/placement/"), (self.w.coordinator, "/my/placement/checkin/"),
                 (self.w.student, "/mentor/checkins/"), (self.w.student, "/coordinator/placements/"),
                 (self.w.rep, "/coordinator/placements/")]
        for user, url in cases:
            self.client.force_login(user)
            with self.subTest(role=user.role, url=url):
                self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.w.rep)
        self.assertEqual(self.client.post(f"/coordinator/placements/{self.placement.pk}/complete/").status_code, 404)
        self.placement.refresh_from_db()
        self.assertEqual(self.placement.state, "ACTIVE")


class CoordinatorCheckinViewTests(TestCase):
    """AC8.3: the coordinator can read every check-in and the mentor's response (read only)."""

    def setUp(self):
        self.w = make_world()
        self.placement = make_placement(self.w)
        Placement.objects.filter(pk=self.placement.pk).update(start_date=MONDAY, end_date=date(2027, 3, 26))
        note = checkin(self.w.student, self.placement, today=date(2027, 1, 12), blocker="BLOCKER-TEXT")
        services.give_feedback(self.w.rep, note, comment="FEEDBACK-TEXT")
        checkin(self.w.student, self.placement, today=date(2027, 1, 19), accomplishment="UNANSWERED-NOTE")
        self.url = f"/coordinator/placements/{self.placement.pk}/"

    def test_detail_shows_goals_checkins_feedback_and_overdue_week(self):
        self.client.force_login(self.w.coordinator)
        with mock.patch.object(queue, "project_today", return_value=date(2027, 1, 25)):
            response = self.client.get(self.url)
        for text in ("Clean the survey data", "Cleaned 2 tables", "BLOCKER-TEXT", "FEEDBACK-TEXT",
                     "UNANSWERED-NOTE", "Waiting for mentor", self.w.rep.name):
            self.assertContains(response, text)
        self.assertContains(response, "No check-in for the week of 4 Jan 2027")  # week 1 skipped
        self.assertNotContains(response, 'name="comment"')  # coordinator cannot reply as mentor

    def test_list_and_queue_link_to_detail(self):
        self.client.force_login(self.w.coordinator)
        self.assertContains(self.client.get("/coordinator/placements/"), f'href="{self.url}"')
        with mock.patch.object(queue, "project_today", return_value=date(2027, 1, 25)):
            items = queue.build_queue()[1]
        overdue_item = next(i for i in items if i["kind"] == "Overdue check-in")
        self.assertEqual(overdue_item["url"], self.url)
        # KD-08: dated from when the oldest missing week (4 Jan) became overdue: 18 Jan 00:00 IST.
        self.assertEqual(overdue_item["since"].isoformat(), "2027-01-18T00:00:00+05:30")

    def test_complete_from_detail_returns_to_detail(self):
        self.client.force_login(self.w.coordinator)
        response = self.client.post(f"/coordinator/placements/{self.placement.pk}/complete/", {"next": "detail"})
        self.assertRedirects(response, self.url)
        page = self.client.get(self.url)
        self.assertContains(page, "Completed")
        self.assertRegex(page.content.decode(), r"\d{2}:\d{2} IST</time> by ")  # PR #4 review: show the zone

    @override_settings(TIME_ZONE="UTC")  # server zone UTC: IST must come from the display zone, not settings
    def test_completed_time_is_converted_to_ist(self):
        # 20 Jan 2027 20:00 UTC is 21 Jan 2027 01:30 IST: the date and the clock both change.
        stored = datetime(2027, 1, 20, 20, 0, tzinfo=dt_timezone.utc)
        Placement.objects.filter(pk=self.placement.pk).update(
            state="COMPLETED", completed_at=stored, completed_by=self.w.coordinator)
        self.client.force_login(self.w.coordinator)
        page = self.client.get(self.url).content.decode()
        self.assertIn("21 Jan 2027, 01:30 IST</time>", page)
        self.assertIn('datetime="2027-01-21T01:30:00+05:30"', page)  # machine-readable value carries the offset
        self.assertNotIn("20 Jan 2027, 20:00", page)

    def test_only_coordinator_can_open_detail(self):
        for user in (self.w.student, self.w.rep, self.w.rep2, self.w.other_rep):
            self.client.force_login(user)
            with self.subTest(user=user.email):
                self.assertEqual(self.client.get(self.url).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)
