"""DT-16: the M4 demo journey end to end, through the real pages only.

Opportunity -> Application -> Recommendation -> Coordinator decision ->
Placement + goals -> Weekly check-in -> Mentor feedback -> Completion,
checking FR10 notices reach the right person at each step.
"""

from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from apps.applications.models import Application
from apps.dashboard.models import Notification
from apps.opportunities.models import Opportunity
from apps.placements.models import Placement

from .testing import make_world


class DemoJourneyTests(TestCase):
    def setUp(self):
        self.w = make_world()

    def act(self, user, method, url, data=None):
        self.client.force_login(user)
        with self.captureOnCommitCallbacks(execute=True):
            response = getattr(self.client, method)(url, data or {}, follow=True)
        self.assertEqual(response.status_code, 200, url)
        return response

    def notices(self, user):
        return set(Notification.objects.filter(recipient=user).values_list("event_type", flat=True))

    def test_full_journey(self):
        w = self.w
        local = timezone.localtime(timezone.now())
        self.act(w.rep, "post", "/org/opportunities/new/", {
            "title": "Journey Intern", "description": "Learn", "eligibility": "Any", "mode": "REMOTE",
            "location": "", "start_date": (local + timedelta(days=20)).strftime("%Y-%m-%d"),
            "end_date": (local + timedelta(days=80)).strftime("%Y-%m-%d"),
            "deadline": (local + timedelta(days=9)).strftime("%Y-%m-%dT%H:%M"), "mentor": w.rep.pk,
            "action": "submit"})
        opp = Opportunity.objects.get(title="Journey Intern")
        self.act(w.coordinator, "post", f"/coordinator/opportunities/{opp.pk}/approve/")

        response = self.act(w.student, "post", f"/opportunities/{opp.pk}/apply/",
                            {"statement": "I want to learn", "year_of_study": "3", "skills": "SQL"})
        self.assertContains(response, "Application sent")
        app = Application.objects.get(opportunity=opp)

        self.act(w.rep, "post", f"/org/applications/{app.pk}/recommend/",
                 {"suggestion": "SELECT", "rationale": "PRIVATE-REC-TEXT"})
        decide = f"/coordinator/applications/{app.pk}/decide/"
        self.act(w.coordinator, "post", decide, {"new_status": "UNDER_REVIEW", "public_reason": "Checking fit",
                                                 "public_next_step": "Wait a few days"})
        response = self.act(w.coordinator, "post", decide, {
            "new_status": "SELECTED", "public_reason": "Great match", "public_next_step": "Open your placement",
            "internal_note": "PRIVATE-NOTE-TEXT", "goal_1": "Build one report", "goal_2": "Automate a check"})
        self.assertContains(response, "Placement and learning goals created.")

        response = self.act(w.student, "get", "/my/applications/")
        self.assertContains(response, "Great match")
        self.assertNotContains(response, "PRIVATE-NOTE-TEXT")
        self.assertNotContains(response, "PRIVATE-REC-TEXT")
        # Under review -> Selected: the tracker must not claim the application was shortlisted
        self.assertContains(response, "Shortlisted<span class=\"visually-hidden\"> (skipped)</span>", html=False)
        placement =Placement.objects.get(application=app)
        goal = placement.goals.first()
        self.assertContains(self.act(w.student, "get", "/my/placement/"), "Build one report")
        self.act(w.student, "post", "/my/placement/checkin/",
                 {"goal": goal.pk, "accomplishment": "Drafted the report", "next_step": "Review it"})

        checkin = placement.checkins.get()
        self.assertContains(self.act(w.rep, "get", "/mentor/checkins/"), "Drafted the report")
        self.act(w.rep, "post", f"/mentor/checkins/{checkin.pk}/feedback/", {"comment": "Solid draft"})
        page = self.act(w.student, "get", "/my/placement/")
        self.assertContains(page, "Solid draft")
        # weekly progress panel: titled, counts the check-in, and shows the mentor's reply in the week strip
        self.assertContains(page, '<h2 id="weeks-title">Weekly progress</h2>', html=False)
        self.assertContains(page, "1 check-in sent")
        self.assertContains(page, "Mentor replied")

        self.act(w.coordinator, "post", f"/coordinator/placements/{placement.pk}/complete/")
        placement.refresh_from_db()
        self.assertEqual(placement.state, "COMPLETED")

        self.assertEqual(self.notices(w.coordinator), {"OPP_SUBMITTED", "RECOMMENDATION_ADDED"})
        self.assertEqual(self.notices(w.rep), {"OPP_PUBLISHED", "APP_SUBMITTED", "PLACEMENT_CREATED"})
        self.assertEqual(self.notices(w.rep2), {"OPP_PUBLISHED", "APP_SUBMITTED"})  # not the mentor
        self.assertEqual(self.notices(w.student), {"OPP_PUBLISHED", "STATUS_CHANGED", "PLACEMENT_CREATED",
                                                   "FEEDBACK_ADDED"})
        self.assertEqual(self.notices(w.other_student), {"OPP_PUBLISHED"})  # announced, nothing private
        self.assertFalse(Notification.objects.filter(recipient=w.other_rep).exists())
        for text in ("PRIVATE-NOTE-TEXT", "PRIVATE-REC-TEXT", "Great match"):
            self.assertFalse(Notification.objects.filter(message__contains=text).exists())
