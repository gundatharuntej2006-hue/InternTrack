"""DT-4: Kunal's RA-11 services running on the real Opportunity models.

apps/core/test_opportunities.py keeps the full rule matrix against isolated
fixture tables. These tests prove the same services work unchanged on the
production models and migrations.
"""

from datetime import timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import Organization, User
from apps.core.history import AppendOnlyError

from . import services
from .models import Opportunity, OpportunityEvent


def make_people(org_name="Synthetic Labs"):
    org = Organization.objects.create(name=org_name)
    rep = User.objects.create_user(f"rep@{org_name.split()[0].lower()}.example", "x", name="Rep",
                                   role="ORG_REP", organization=org)
    return org, rep


class OpportunityServicesOnRealModelsTests(TestCase):
    def setUp(self):
        self.now = timezone.now()
        self.org, self.rep = make_people()
        self.other_org, self.other_rep = make_people("Other Corp")
        self.coordinator = User.objects.create_user("coord@example.edu", "x", name="Coord", role="COORDINATOR")
        self.draft = services.save_draft(
            Opportunity(organization=self.org), self.rep,
            {"title": "Data intern", "description": "Clean data", "eligibility": "Year 2+",
             "mode": "REMOTE", "start_date": (self.now + timedelta(days=10)).date(),
             "end_date": (self.now + timedelta(days=60)).date(),
             "deadline": self.now + timedelta(days=5), "mentor_id": self.rep.pk},
        )

    def test_draft_to_published_journey(self):
        self.assertEqual(self.draft.state, Opportunity.State.DRAFT)
        self.assertEqual(self.draft.created_by, self.rep)
        visible = lambda: services.student_visible(Opportunity.objects.all(), now=self.now)
        self.assertFalse(visible().exists())

        pending = services.submit_for_review(self.draft, self.rep, now=self.now)
        self.assertFalse(visible().exists())
        published = services.approve(pending, self.coordinator, now=self.now)

        self.assertEqual(published.state, Opportunity.State.PUBLISHED)
        self.assertEqual(published.approved_by, self.coordinator)
        self.assertEqual(list(visible()), [published])
        self.assertEqual(
            list(published.review_events.values_list("from_state", "to_state")),
            [("", "DRAFT"), ("DRAFT", "PENDING_REVIEW"), ("PENDING_REVIEW", "PUBLISHED")],
        )

    def test_return_then_resubmit(self):
        pending = services.submit_for_review(self.draft, self.rep, now=self.now)
        returned = services.return_for_changes(pending, self.coordinator, "Add the stipend details.")
        self.assertEqual(returned.return_reason, "Add the stipend details.")
        again = services.submit_for_review(returned, self.rep, now=self.now)
        self.assertEqual(again.state, Opportunity.State.PENDING_REVIEW)

    def test_other_org_rep_and_student_are_denied(self):
        student = User.objects.create_user("stu@example.edu", "x", name="Stu", role="STUDENT")
        for actor in (self.other_rep, student):
            with self.subTest(role=actor.role), self.assertRaises(PermissionDenied):
                services.submit_for_review(self.draft, actor, now=self.now)
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.state, Opportunity.State.DRAFT)

    def test_mentor_from_another_org_blocks_submission(self):
        Opportunity.objects.filter(pk=self.draft.pk).update(mentor=self.other_rep)
        self.draft.refresh_from_db()
        with self.assertRaises(ValidationError) as ctx:
            services.submit_for_review(self.draft, self.rep, now=self.now)
        self.assertIn("mentor", ctx.exception.message_dict)

    def test_deadline_expiry_closes_and_hides(self):
        published = services.approve(services.submit_for_review(self.draft, self.rep, now=self.now),
                                     self.coordinator, now=self.now)
        later = published.deadline + timedelta(seconds=1)
        closed = services.expire(published, now=later)
        self.assertEqual(closed.state, Opportunity.State.CLOSED)
        self.assertIsNone(closed.review_events.last().actor)

    def test_start_after_end_rejected_by_database(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Opportunity.objects.filter(pk=self.draft.pk).update(
                start_date=self.now.date() + timedelta(days=9), end_date=self.now.date())

    def test_review_history_is_append_only(self):
        event = OpportunityEvent.objects.get(opportunity=self.draft)
        event.reason = "edited"
        with self.assertRaises(AppendOnlyError):
            event.save()
        with self.assertRaises(AppendOnlyError):
            event.delete()
