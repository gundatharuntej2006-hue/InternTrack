"""FR4 apply-once and FR5 recommendation: services and pages."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import close_old_connections
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from apps.core.testing import make_opportunity, make_world
from apps.dashboard.models import Notification
from apps.opportunities.models import Opportunity

from . import services
from .models import Application, Recommendation, StatusEvent


class ApplyServiceTests(TestCase):
    def setUp(self):
        self.w = make_world()

    def test_apply_creates_submitted_application_with_one_event(self):
        with self.captureOnCommitCallbacks(execute=True):
            app = services.apply(self.w.student, self.w.published, statement="Keen")
        self.assertEqual(app.status, "SUBMITTED")
        self.assertEqual(app.public_next_step, services.DEFAULT_NEXT_STEP["SUBMITTED"])
        event = StatusEvent.objects.get(application=app)
        self.assertEqual((event.from_status, event.to_status, event.actor), ("", "SUBMITTED", self.w.student))
        self.assertEqual(Notification.objects.filter(event_type="APP_SUBMITTED").count(), 2)

    def test_second_apply_rejected_and_identifies_existing(self):
        first = services.apply(self.w.student, self.w.published, statement="Keen")
        with self.assertRaises(services.AlreadyApplied) as ctx:
            services.apply(self.w.student, self.w.published, statement="Again")
        self.assertEqual(ctx.exception.application, first)
        self.assertEqual(Application.objects.count(), 1)
        self.assertEqual(StatusEvent.objects.count(), 1)

    def test_closed_draft_and_expired_reject_without_records(self):
        closed = make_opportunity(self.w.rep, self.w.coordinator, state="CLOSED", title="Closed")
        draft = make_opportunity(self.w.rep, self.w.coordinator, state="DRAFT", title="Draft")
        for opp in (closed, draft):
            with self.subTest(state=opp.state), self.assertRaisesMessage(ValidationError, services.CLOSED_MESSAGE):
                services.apply(self.w.student, opp, statement="Hi")
        deadline = self.w.published.deadline
        with self.assertRaisesMessage(ValidationError, services.CLOSED_MESSAGE):
            services.apply(self.w.student, self.w.published, statement="Hi", now=deadline)  # exact deadline
        self.assertFalse(Application.objects.exists())
        self.assertFalse(StatusEvent.objects.exists())

    def test_only_active_students_apply(self):
        for actor in (self.w.rep, self.w.coordinator):
            with self.subTest(role=actor.role), self.assertRaises(PermissionDenied):
                services.apply(actor, self.w.published, statement="Hi")

    def test_blank_statement_rejected(self):
        with self.assertRaises(ValidationError):
            services.apply(self.w.student, self.w.published, statement="  ")


class RecommendServiceTests(TestCase):
    def setUp(self):
        self.w = make_world()
        self.app = services.apply(self.w.student, self.w.published, statement="Keen")

    def test_recommendation_is_advice_only(self):
        with self.captureOnCommitCallbacks(execute=True):
            rec = services.recommend(self.w.rep, self.app, suggestion="SELECT", rationale="Great fit")
        self.app.refresh_from_db()
        self.assertEqual(self.app.status, "SUBMITTED")
        self.assertEqual(StatusEvent.objects.filter(application=self.app).count(), 1)
        self.assertFalse(hasattr(self.app, "placement") and self.app.placement)
        self.assertEqual((rec.representative, rec.suggestion), (self.w.rep, "SELECT"))
        self.assertTrue(Notification.objects.filter(recipient=self.w.coordinator,
                                                    event_type="RECOMMENDATION_ADDED").exists())

    def test_other_org_rep_denied(self):
        with self.assertRaises(PermissionDenied):
            services.recommend(self.w.other_rep, self.app, suggestion="SELECT", rationale="x")
        self.assertFalse(Recommendation.objects.exists())

    def test_invalid_input_and_decided_application(self):
        with self.assertRaises(ValidationError):
            services.recommend(self.w.rep, self.app, suggestion="HIRE", rationale="x")
        with self.assertRaises(ValidationError):
            services.recommend(self.w.rep, self.app, suggestion="SELECT", rationale=" ")
        Application.objects.filter(pk=self.app.pk).update(status="DECLINED")
        with self.assertRaisesMessage(ValidationError, services.DECIDED_MESSAGE):
            services.recommend(self.w.rep, self.app, suggestion="SELECT", rationale="x")


class ConcurrentApplyTests(TransactionTestCase):
    """AC4.3: two simultaneous submissions by one student create one application."""

    def test_concurrent_double_submit_creates_one(self):
        w = make_world()
        barrier = Barrier(2)

        def attempt():
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                services.apply(w.student, w.published, statement="Race")
                return "created"
            except services.AlreadyApplied:
                return "duplicate"
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = sorted(f.result() for f in [pool.submit(attempt), pool.submit(attempt)])
        self.assertEqual(results, ["created", "duplicate"])
        self.assertEqual(Application.objects.count(), 1)
        self.assertEqual(StatusEvent.objects.count(), 1)


class StudentApplicationPageTests(TestCase):
    def setUp(self):
        self.w = make_world()
        self.client.force_login(self.w.student)
        self.url = f"/opportunities/{self.w.published.pk}/apply/"

    def post(self, **overrides):
        data = {"statement": "I like data", "year_of_study": "2", "skills": "SQL"}
        data.update(overrides)
        return self.client.post(self.url, data, follow=True)

    def test_apply_then_see_receipt_and_timeline(self):
        page = self.client.get(self.url)
        self.assertContains(page, 'value="2" selected')  # prefilled from profile
        response = self.post()
        self.assertContains(response, "Application sent")
        self.assertContains(response, "Wait for coordinator review.")
        self.assertContains(response, "(Student)")
        app = Application.objects.get()
        self.assertEqual(app.eligibility_answers, {"year of study": "2", "skills": "SQL"})
        detail = self.client.get(f"/opportunities/{self.w.published.pk}/")
        self.assertContains(detail, "You applied on")

    def test_second_attempt_redirects_with_message(self):
        self.post()
        response = self.post(statement="Again")
        self.assertContains(response, services.ALREADY_APPLIED_MESSAGE)
        self.assertEqual(Application.objects.count(), 1)

    def test_deadline_passing_between_page_load_and_post(self):
        self.client.get(self.url)
        Opportunity.objects.filter(pk=self.w.published.pk).update(deadline=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.post().status_code, 404)
        self.assertFalse(Application.objects.exists())

    def test_validation_errors_shown(self):
        response = self.client.post(self.url, {"statement": "", "year_of_study": ""})
        self.assertContains(response, "Please fix the following")
        self.assertFalse(Application.objects.exists())

    def test_my_list_shows_only_own_and_no_internal_notes(self):
        services.apply(self.w.other_student, self.w.published, statement="Other student secret")
        app = services.apply(self.w.student, self.w.other_published, statement="Mine")
        StatusEvent.objects.create(application=app, from_status="SUBMITTED", to_status="UNDER_REVIEW",
                                   actor=self.w.coordinator, public_reason="Reviewing",
                                   internal_note="CONFIDENTIAL-NOTE")
        response = self.client.get("/my/applications/")
        self.assertContains(response, "Other Org Intern")
        self.assertContains(response, "Reviewing")
        self.assertNotContains(response, "Other student secret")
        self.assertNotContains(response, "CONFIDENTIAL-NOTE")


class OrganizationApplicantPageTests(TestCase):
    def setUp(self):
        self.w = make_world()
        self.app = services.apply(self.w.student, self.w.published, statement="Keen statement",
                                  eligibility_answers={"year of study": "2", "skills": "SQL"})
        self.client.force_login(self.w.rep)

    def test_applicants_visible_to_own_org_only(self):
        response = self.client.get(f"/org/opportunities/{self.w.published.pk}/applicants/")
        self.assertContains(response, "Keen statement")
        self.assertContains(response, "Year of study")
        self.client.force_login(self.w.other_rep)
        self.assertEqual(self.client.get(f"/org/opportunities/{self.w.published.pk}/applicants/").status_code, 404)

    def test_recommend_via_page(self):
        response = self.client.post(f"/org/applications/{self.app.pk}/recommend/",
                                    {"suggestion": "SHORTLIST", "rationale": "Solid"}, follow=True)
        self.assertContains(response, "Recommendation sent")
        self.assertContains(response, "You recommended <strong>Shortlist</strong>", html=False)
        self.app.refresh_from_db()
        self.assertEqual(self.app.status, "SUBMITTED")

    def test_cross_org_recommend_is_404_and_changes_nothing(self):
        self.client.force_login(self.w.other_rep)
        response = self.client.post(f"/org/applications/{self.app.pk}/recommend/",
                                    {"suggestion": "SELECT", "rationale": "x"})
        self.assertEqual(response.status_code, 404)
        self.assertFalse(Recommendation.objects.exists())

    def test_blank_rationale_flashes_error(self):
        response = self.client.post(f"/org/applications/{self.app.pk}/recommend/",
                                    {"suggestion": "SELECT", "rationale": ""}, follow=True)
        self.assertContains(response, "This field is required.")
        self.assertFalse(Recommendation.objects.exists())


class CoordinatorListAndQueueTests(TestCase):
    def setUp(self):
        self.w = make_world()
        self.app = services.apply(self.w.student, self.w.published, statement="Keen")
        services.recommend(self.w.rep, self.app, suggestion="SELECT", rationale="Top pick")
        make_opportunity(self.w.rep, self.w.coordinator, state="PENDING_REVIEW", title="Waiting one")
        self.client.force_login(self.w.coordinator)

    def test_application_list_with_latest_recommendation_and_filters(self):
        response = self.client.get("/coordinator/applications/")
        self.assertContains(response, "Top pick")
        self.assertContains(response, f"/coordinator/applications/{self.app.pk}/decide/")
        self.assertContains(self.client.get("/coordinator/applications/?status=DECLINED"), "No applications match")

    def test_queue_counts_match_records(self):
        response = self.client.get("/coordinator/")
        self.assertEqual(response.context["counts"],
                         {"pending_opportunities": 1, "pending_decisions": 1, "overdue_checkins": 0})
        self.assertContains(response, "Waiting one")
