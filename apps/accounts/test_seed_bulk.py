"""DT-6: volume seed produces exactly 100 students / 20 opportunities / 300 applications, repeatably."""

from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.db.models import Count
from django.test import TestCase, override_settings

from apps.accounts.management.commands.seed_bulk import DOMAIN, Command
from apps.accounts.models import User
from apps.applications.models import Application, StatusEvent
from apps.opportunities.models import Opportunity
from apps.placements.models import Placement


@override_settings(DEBUG=True)
class BulkSeedTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_bulk", stdout=StringIO())

    def test_exact_counts_and_repeatable(self):
        expected = {"students": 100, "opportunities": 20, "applications": 300, "placements": 10}
        self.assertEqual(Command.counts(), expected)
        events = StatusEvent.objects.count()
        out = StringIO()
        call_command("seed_bulk", stdout=out)
        self.assertEqual(Command.counts(), expected)
        self.assertEqual(StatusEvent.objects.count(), events)  # nothing re-applied or re-decided
        self.assertIn("100 students, 20 opportunities, 300 applications", out.getvalue())

    def test_shape_of_the_data(self):
        bulk_apps = Application.objects.filter(student__email__endswith=DOMAIN)
        per_opp = set(bulk_apps.values("opportunity").annotate(n=Count("id")).values_list("n", flat=True))
        self.assertEqual(per_opp, {15})
        per_student = set(bulk_apps.values("student").annotate(n=Count("id")).values_list("n", flat=True))
        self.assertEqual(per_student, {3})
        statuses = dict(bulk_apps.values_list("status").annotate(n=Count("id")))
        self.assertEqual(sum(statuses.values()), 300)
        self.assertEqual(statuses["SELECTED"], 10)
        self.assertTrue({"SUBMITTED", "UNDER_REVIEW", "SHORTLISTED", "DECLINED"} <= set(statuses))
        self.assertEqual(Placement.objects.filter(state="ACTIVE").count(), 10)
        self.assertEqual(set(Opportunity.objects.values_list("state", flat=True)), {"PUBLISHED"})
        self.assertFalse(User.objects.exclude(email__endswith=DOMAIN).exists())

    def test_bulk_students_can_sign_in_and_see_all_open_opportunities(self):
        self.client.post("/login/", {"username": f"bulk.student042@{DOMAIN}", "password": "demo-InternTrack-2026"})
        response = self.client.get("/opportunities/")
        self.assertContains(response, "20 opportunities found")

    def test_demo_seed_still_works_alongside(self):
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(Command.counts()["students"], 100)
        self.assertEqual(User.objects.filter(email__endswith="@demo.interntrack.example").count(), 8)

    @override_settings(DEBUG=False)
    def test_refuses_without_debug(self):
        with self.assertRaises(CommandError):
            call_command("seed_bulk", stdout=StringIO())
