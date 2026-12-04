"""DT-3 (KAN-30) / FR1: sign-in, sign-out, rate limit, role homes and access rules."""

from io import StringIO

from django.contrib.auth import SESSION_KEY
from django.core.cache import cache
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.applications import services as application_services
from apps.core.permissions import applications_for, opportunities_for, placements_for
from apps.core.testing import PASSWORD, make_opportunity, make_user, make_world
from apps.dashboard.models import Notification
from apps.placements.models import Placement

from . import ratelimit
from .models import User

LOGIN = "/login/"


class LoginTests(TestCase):
    def setUp(self):
        cache.clear()
        self.w = make_world()

    def login(self, email, password=PASSWORD, **extra):
        return self.client.post(LOGIN, {"username": email, "password": password}, **extra)

    def test_login_page_renders(self):
        response = self.client.get(LOGIN)
        self.assertContains(response, "University email")
        self.assertContains(response, "csrfmiddlewaretoken")

    def test_each_role_lands_on_its_home(self):
        homes = {self.w.student: "/opportunities/", self.w.coordinator: "/coordinator/",
                 self.w.rep: "/org/opportunities/"}
        for user, home in homes.items():
            with self.subTest(role=user.role):
                self.client.logout()
                response = self.login(user.email, follow=True)
                self.assertEqual(response.redirect_chain[-1][0], home)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(int(self.client.session[SESSION_KEY]), user.pk)

    def test_email_is_case_insensitive(self):
        self.login("STU@Test.Example")
        self.assertIn(SESSION_KEY, self.client.session)

    def test_wrong_password_gives_error_and_no_session(self):
        response = self.login(self.w.student.email, "nope")
        self.assertContains(response, "Email or password is incorrect.")
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_unknown_email_gives_same_error(self):
        self.assertContains(self.login("ghost@test.example"), "Email or password is incorrect.")

    def test_inactive_account_cannot_sign_in(self):
        User.objects.filter(pk=self.w.student.pk).update(is_active=False)
        self.login(self.w.student.email)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_rate_limit_blocks_after_five_failures_even_with_right_password(self):
        for _ in range(ratelimit.MAX_PER_ACCOUNT):
            self.login(self.w.student.email, "wrong")
        response = self.login(self.w.student.email)
        self.assertContains(response, "Too many attempts, wait 1 minute.")
        self.assertNotIn(SESSION_KEY, self.client.session)
        # Another account from the same address is not locked by this account's failures.
        self.login(self.w.other_student.email)
        self.assertIn(SESSION_KEY, self.client.session)

    def test_rate_limit_resets_after_window(self):
        for _ in range(ratelimit.MAX_PER_ACCOUNT):
            self.login(self.w.student.email, "wrong")
        cache.clear()  # window expired
        self.login(self.w.student.email)
        self.assertIn(SESSION_KEY, self.client.session)

    def test_per_ip_limit_across_accounts(self):
        for i in range(ratelimit.MAX_PER_IP):
            self.login(f"guess{i}@test.example", "wrong")
        self.assertContains(self.login(self.w.student.email), "Too many attempts")

    def test_successful_login_clears_failure_count(self):
        for _ in range(ratelimit.MAX_PER_ACCOUNT - 1):
            self.login(self.w.student.email, "wrong")
        self.login(self.w.student.email)
        self.client.logout()
        for _ in range(ratelimit.MAX_PER_ACCOUNT - 1):
            self.login(self.w.student.email, "wrong")
        self.login(self.w.student.email)
        self.assertIn(SESSION_KEY, self.client.session)

    def test_next_redirect_is_honoured_but_not_offsite(self):
        response = self.client.post(LOGIN, {"username": self.w.student.email, "password": PASSWORD,
                                            "next": "/my/applications/"})
        self.assertRedirects(response, "/my/applications/", fetch_redirect_response=False)
        self.client.logout()
        response = self.client.post(LOGIN, {"username": self.w.student.email, "password": PASSWORD,
                                            "next": "https://evil.example/"})
        self.assertEqual(response["Location"], "/")

    def test_logout_requires_post_and_ends_session(self):
        self.client.force_login(self.w.student)
        self.assertEqual(self.client.get("/logout/").status_code, 405)
        self.assertIn(SESSION_KEY, self.client.session)
        response = self.client.post("/logout/")
        self.assertRedirects(response, LOGIN, fetch_redirect_response=False)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_session_cookie_is_http_only(self):
        self.login(self.w.student.email)
        self.assertTrue(self.client.cookies["sessionid"]["httponly"])


class AccessControlTests(TestCase):
    """AC1.2-AC1.4: page-level role checks. Wrong role -> 404, anonymous -> login."""

    PAGES = {
        "STUDENT": ["/opportunities/", "/my/applications/", "/my/placement/"],
        "COORDINATOR": ["/coordinator/", "/coordinator/opportunities/", "/coordinator/applications/",
                        "/coordinator/placements/"],
        "ORG_REP": ["/org/opportunities/", "/org/opportunities/new/", "/mentor/checkins/"],
    }

    @classmethod
    def setUpTestData(cls):
        cls.w = make_world()
        cls.users = {"STUDENT": cls.w.student, "COORDINATOR": cls.w.coordinator, "ORG_REP": cls.w.rep}

    def test_anonymous_is_sent_to_login(self):
        # "/" is the public landing page when signed out (apps/core/test_landing.py); every other page needs login.
        for url in sum(self.PAGES.values(), []) + ["/notices/"]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertRedirects(response, f"{LOGIN}?next={url}", fetch_redirect_response=False)

    def test_each_role_reaches_only_its_pages(self):
        for role, user in self.users.items():
            self.client.force_login(user)
            for page_role, urls in self.PAGES.items():
                for url in urls:
                    with self.subTest(user=role, url=url):
                        expected = 200 if page_role == role else 404
                        self.assertEqual(self.client.get(url).status_code, expected)

    def test_role_less_account_gets_explanation(self):
        user = User.objects.create(email="norole@test.example", name="No Role", role="")
        self.client.force_login(user)
        self.assertEqual(self.client.get("/").status_code, 403)

    def test_unbuilt_contract_pages_answer_501(self):
        self.client.force_login(self.w.coordinator)
        self.assertEqual(self.client.get("/coordinator/export.csv").status_code, 501)


class ScopingHelperTests(TestCase):
    """UA-2 permission matrix for querysets used by every list/detail view."""

    @classmethod
    def setUpTestData(cls):
        cls.w = w = make_world()
        cls.draft = make_opportunity(w.rep, w.coordinator, state="DRAFT", title="Secret draft")
        cls.app = application_services.apply(w.student, w.published, statement="Hi")
        cls.other_app = application_services.apply(w.other_student, w.other_published, statement="Hi")

    def test_opportunities(self):
        w = self.w
        self.assertCountEqual(opportunities_for(w.student), [w.published, w.other_published])
        self.assertCountEqual(opportunities_for(w.rep), [w.published, self.draft])
        self.assertEqual(opportunities_for(w.coordinator).count(), 3)

    def test_applications(self):
        w = self.w
        self.assertEqual(list(applications_for(w.student)), [self.app])
        self.assertEqual(list(applications_for(w.rep)), [self.app])
        self.assertEqual(list(applications_for(w.other_rep)), [self.other_app])
        self.assertEqual(applications_for(w.coordinator).count(), 2)

    def test_placements_follow_mentor_assignment_not_org(self):
        w = self.w
        placement = Placement.objects.create(application=self.app, student=w.student, mentor=w.rep,
                                             start_date=w.published.start_date, end_date=w.published.end_date)
        self.assertEqual(list(placements_for(w.rep)), [placement])
        self.assertEqual(list(placements_for(w.rep2)), [])  # same org, not assigned
        self.assertEqual(list(placements_for(w.other_student)), [])
        self.assertEqual(list(placements_for(w.student)), [placement])


class NoticeTests(TestCase):
    def setUp(self):
        self.w = make_world()

    def test_only_own_notices_and_mark_read(self):
        mine = Notification.objects.create(recipient=self.w.student, event_type="STATUS_CHANGED",
                                           message="Your application status changed.", url="/my/applications/")
        Notification.objects.create(recipient=self.w.other_student, event_type="STATUS_CHANGED",
                                    message="Someone else's notice")
        self.client.force_login(self.w.student)
        response = self.client.get("/notices/")
        self.assertContains(response, mine.message)
        self.assertNotContains(response, "Someone else")
        self.assertContains(response, "(1 unread)")
        self.client.post("/notices/", {"mark_all_read": "1"})
        mine.refresh_from_db()
        self.assertIsNotNone(mine.read_at)


class SeedDemoTests(TestCase):
    @override_settings(DEBUG=True)
    def test_seed_is_idempotent_and_accounts_work(self):
        call_command("seed_demo", password=PASSWORD, stdout=StringIO())
        counts = User.objects.count()
        call_command("seed_demo", password=PASSWORD, stdout=StringIO())
        self.assertEqual(User.objects.count(), counts)
        from apps.dashboard.queue import build_queue
        from apps.placements.models import CheckIn, Feedback, Placement
        placement = Placement.objects.get()  # still exactly one after the second run
        self.assertEqual((placement.state, placement.goals.count(), CheckIn.objects.count(),
                          Feedback.objects.count()), ("ACTIVE", 3, 1, 1))
        self.assertEqual(build_queue()[0]["overdue_checkins"], 1)
        self.assertEqual(set(User.objects.values_list("role", flat=True)), {"STUDENT", "COORDINATOR", "ORG_REP"})
        cache.clear()
        self.client.post(LOGIN, {"username": "coordinator@demo.interntrack.example", "password": PASSWORD})
        self.assertIn(SESSION_KEY, self.client.session)
        self.assertContains(self.client.get("/coordinator/"), "waiting for review")

    @override_settings(DEBUG=False)
    def test_refuses_without_debug(self):
        with self.assertRaises(CommandError):
            call_command("seed_demo", stdout=StringIO())

    def test_demo_users_use_reserved_domain(self):
        with override_settings(DEBUG=True):
            call_command("seed_demo", stdout=StringIO())
        self.assertFalse(User.objects.exclude(email__endswith="@demo.interntrack.example").exists())
        make_user("x@test.example", "STUDENT")  # sanity: other users unaffected
