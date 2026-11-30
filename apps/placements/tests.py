"""DT-4: database constraints for applications and placements (UA-2 section 4)."""

from datetime import date, timedelta

from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import Organization, User
from apps.applications.models import Application, StatusEvent
from apps.core.history import AppendOnlyError
from apps.opportunities.models import Opportunity

from .models import CheckIn, Feedback, LearningGoal, Placement


class SchemaConstraintTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.org = Organization.objects.create(name="Synthetic Labs")
        cls.rep = User.objects.create_user("rep@x.example", "x", name="Rep", role="ORG_REP", organization=cls.org)
        cls.student = User.objects.create_user("stu@x.example", "x", name="Stu", role="STUDENT")

    def opportunity(self, title="Intern"):
        return Opportunity.objects.create(
            organization=self.org, created_by=self.rep, mentor=self.rep, title=title,
            state=Opportunity.State.PUBLISHED, deadline=timezone.now() + timedelta(days=3),
            start_date=date(2027, 1, 4), end_date=date(2027, 3, 26),
        )

    def application(self, opportunity=None, status=Application.Status.SELECTED):
        return Application.objects.create(student=self.student, opportunity=opportunity or self.opportunity(),
                                          statement="Interested", status=status)

    def placement(self, application=None, state=Placement.State.ACTIVE):
        app = application or self.application()
        return Placement.objects.create(application=app, student=self.student, mentor=self.rep,
                                        start_date=app.opportunity.start_date,
                                        end_date=app.opportunity.end_date, state=state)

    def test_one_application_per_student_per_opportunity(self):
        opp = self.opportunity()
        self.application(opp)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.application(opp)

    def test_status_events_are_append_only(self):
        event = StatusEvent.objects.create(application=self.application(), to_status="SUBMITTED",
                                           actor=self.student)
        self.assertEqual(event.actor_role, "Student")
        with self.assertRaises(AppendOnlyError):
            event.save()

    def test_one_placement_per_application(self):
        app = self.application()
        self.placement(app)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.placement(app, state=Placement.State.COMPLETED)

    def test_at_most_one_active_placement_per_student(self):
        self.placement()
        self.placement(state=Placement.State.COMPLETED)  # completed ones don't count
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.placement()

    def test_goal_positions_unique_and_between_1_and_3(self):
        p = self.placement()
        LearningGoal.objects.create(placement=p, position=1, text="SQL")
        with self.assertRaises(IntegrityError), transaction.atomic():
            LearningGoal.objects.create(placement=p, position=1, text="dup")
        with self.assertRaises(IntegrityError), transaction.atomic():
            LearningGoal.objects.create(placement=p, position=4, text="too many")

    def test_one_checkin_per_week_and_one_feedback_per_checkin(self):
        p = self.placement()
        goal = LearningGoal.objects.create(placement=p, position=1, text="SQL")
        week = date(2027, 1, 4)
        checkin = CheckIn.objects.create(placement=p, goal=goal, week_start=week,
                                         accomplishment="Done", next_step="More")
        self.assertEqual(p.opportunity, p.application.opportunity)
        with self.assertRaises(IntegrityError), transaction.atomic():
            CheckIn.objects.create(placement=p, goal=goal, week_start=week, accomplishment="x", next_step="y")
        Feedback.objects.create(checkin=checkin, mentor=self.rep, comment="Good")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Feedback.objects.create(checkin=checkin, mentor=self.rep, comment="Again")
