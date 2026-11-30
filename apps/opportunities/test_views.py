"""FR2/FR3 through the real pages: org draft -> coordinator publish -> student listing."""

from datetime import timedelta, timezone as dt_timezone

from django.test import TestCase
from django.utils import timezone

from apps.core.testing import make_opportunity, make_world
from apps.dashboard.models import Notification

from .models import Opportunity


def form_data(w, action="submit", **overrides):
    now = timezone.localtime(timezone.now() + timedelta(days=7))
    data = {
        "title": "Web Intern", "description": "Build pages", "eligibility": "Year 2+", "mode": "HYBRID",
        "location": "Bengaluru", "start_date": (now + timedelta(days=7)).strftime("%Y-%m-%d"),
        "end_date": (now + timedelta(days=60)).strftime("%Y-%m-%d"),
        "deadline": now.strftime("%Y-%m-%dT%H:%M"), "mentor": str(w.rep.pk), "action": action,
    }
    data.update(overrides)
    return data


class OrganizationDraftTests(TestCase):
    def setUp(self):
        self.w = make_world()
        self.client.force_login(self.w.rep)

    def test_save_draft_with_title_only(self):
        response = self.client.post("/org/opportunities/new/", {"title": "Half done", "action": "save"})
        self.assertRedirects(response, "/org/opportunities/")
        opp = Opportunity.objects.get(title="Half done")
        self.assertEqual((opp.state, opp.organization, opp.created_by), ("DRAFT", self.w.org, self.w.rep))

    def test_posted_ownership_fields_are_ignored(self):
        self.client.post("/org/opportunities/new/", {
            "title": "Sneaky", "action": "save", "organization": self.w.other_org.pk, "state": "PUBLISHED",
            "approved_by": self.w.coordinator.pk})
        opp = Opportunity.objects.get(title="Sneaky")
        self.assertEqual((opp.organization, opp.state, opp.approved_by), (self.w.org, "DRAFT", None))

    def test_submit_complete_draft_requests_review_and_notifies_coordinator(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post("/org/opportunities/new/", form_data(self.w))
        opp = Opportunity.objects.get(title="Web Intern")
        self.assertEqual(opp.state, "PENDING_REVIEW")
        self.assertTrue(Notification.objects.filter(recipient=self.w.coordinator, event_type="OPP_SUBMITTED").exists())

    def test_deadline_is_read_as_ist(self):
        self.client.post("/org/opportunities/new/", form_data(self.w, deadline="2030-01-01T17:00"))
        deadline = Opportunity.objects.get(title="Web Intern").deadline
        self.assertEqual(deadline.astimezone(dt_timezone.utc).strftime("%H:%M"), "11:30")

    def test_incomplete_submit_shows_errors_and_saves_nothing(self):
        response = self.client.post("/org/opportunities/new/", {"title": "Bare", "action": "submit"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Required before you submit for review.")
        self.assertFalse(Opportunity.objects.filter(title="Bare").exists())

    def test_onsite_without_location_is_rejected(self):
        response = self.client.post("/org/opportunities/new/", form_data(self.w, mode="ONSITE", location=""))
        self.assertContains(response, "Location is required")

    def test_mentor_from_other_org_not_accepted(self):
        response = self.client.post("/org/opportunities/new/", form_data(self.w, mentor=str(self.w.other_rep.pk)))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Opportunity.objects.filter(title="Web Intern").exists())

    def test_edit_prefills_and_updates_draft(self):
        draft = make_opportunity(self.w.rep, self.w.coordinator, state="DRAFT", title="Old title")
        page = self.client.get(f"/org/opportunities/{draft.pk}/edit/")
        self.assertContains(page, 'value="Old title"')
        self.assertContains(page, draft.start_date.strftime("%Y-%m-%d"))
        self.client.post(f"/org/opportunities/{draft.pk}/edit/", form_data(self.w, title="New title", action="save"))
        draft.refresh_from_db()
        self.assertEqual((draft.title, draft.state), ("New title", "DRAFT"))

    def test_other_org_opportunity_is_404(self):
        draft = make_opportunity(self.w.other_rep, self.w.coordinator, state="DRAFT")
        self.assertEqual(self.client.get(f"/org/opportunities/{draft.pk}/edit/").status_code, 404)
        self.assertEqual(self.client.post(f"/org/opportunities/{draft.pk}/submit/").status_code, 404)

    def test_pending_or_published_cannot_be_edited(self):
        response = self.client.get(f"/org/opportunities/{self.w.published.pk}/edit/", follow=True)
        self.assertContains(response, "Only Draft or Returned opportunities can be edited.")

    def test_returned_shows_reason_and_can_resubmit(self):
        returned = make_opportunity(self.w.rep, self.w.coordinator, state="RETURNED", title="Needs fixes")
        self.assertContains(self.client.get("/org/opportunities/"), "Returned because: Fix it")
        self.assertContains(self.client.get(f"/org/opportunities/{returned.pk}/edit/"), "Returned by the coordinator")
        self.client.post(f"/org/opportunities/{returned.pk}/submit/")
        returned.refresh_from_db()
        self.assertEqual(returned.state, "PENDING_REVIEW")

    def test_org_list_shows_only_own_with_applicant_count(self):
        response = self.client.get("/org/opportunities/")
        self.assertContains(response, "Published Intern")
        self.assertNotContains(response, "Other Org Intern")


class CoordinatorReviewTests(TestCase):
    def setUp(self):
        self.w = make_world()
        self.pending = make_opportunity(self.w.rep, self.w.coordinator, state="PENDING_REVIEW", title="To review")
        self.client.force_login(self.w.coordinator)

    def test_review_list_shows_pending_and_published(self):
        response = self.client.get("/coordinator/opportunities/")
        self.assertContains(response, "To review")
        self.assertContains(response, "Published Intern")

    def test_approve_publishes_and_notifies_reps(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(f"/coordinator/opportunities/{self.pending.pk}/approve/")
        self.pending.refresh_from_db()
        self.assertEqual((self.pending.state, self.pending.approved_by), ("PUBLISHED", self.w.coordinator))
        published = Notification.objects.filter(event_type="OPP_PUBLISHED")
        # UA-3 section 7: owning org reps (rep, rep2) and active students (student, other_student).
        self.assertEqual(set(published.values_list("recipient", flat=True)),
                         {self.w.rep.pk, self.w.rep2.pk, self.w.student.pk, self.w.other_student.pk})
        self.assertEqual(published.get(recipient=self.w.student).message, "A new internship is open: To review.")
        self.assertFalse(published.filter(recipient=self.w.other_rep).exists())

    def test_return_needs_reason(self):
        response = self.client.post(f"/coordinator/opportunities/{self.pending.pk}/return/", {"reason": " "},
                                    follow=True)
        self.assertContains(response, "Explain what the organization should change.")
        self.pending.refresh_from_db()
        self.assertEqual(self.pending.state, "PENDING_REVIEW")
        self.client.post(f"/coordinator/opportunities/{self.pending.pk}/return/", {"reason": "Add stipend"})
        self.pending.refresh_from_db()
        self.assertEqual((self.pending.state, self.pending.return_reason), ("RETURNED", "Add stipend"))

    def test_close_hides_from_students_immediately(self):
        self.client.post(f"/coordinator/opportunities/{self.w.published.pk}/close/", {"reason": "Filled"})
        self.client.force_login(self.w.student)
        listing = self.client.get("/opportunities/")
        self.assertNotContains(listing, f'href="/opportunities/{self.w.published.pk}/"')
        self.assertContains(listing, "1 opportunity found")
        self.assertEqual(self.client.get(f"/opportunities/{self.w.published.pk}/").status_code, 404)

    def test_approve_twice_shows_error_not_crash(self):
        self.client.post(f"/coordinator/opportunities/{self.pending.pk}/approve/")
        response = self.client.post(f"/coordinator/opportunities/{self.pending.pk}/approve/", follow=True)
        self.assertContains(response, "Only Pending Review opportunities may be published.")

    def test_get_on_action_url_not_allowed(self):
        self.assertEqual(self.client.get(f"/coordinator/opportunities/{self.pending.pk}/approve/").status_code, 405)

    def test_non_coordinators_cannot_approve(self):
        for user in (self.w.rep, self.w.student):
            self.client.force_login(user)
            self.assertEqual(self.client.post(f"/coordinator/opportunities/{self.pending.pk}/approve/").status_code,
                             404)
        self.pending.refresh_from_db()
        self.assertEqual(self.pending.state, "PENDING_REVIEW")


class StudentBrowseTests(TestCase):
    def setUp(self):
        self.w = make_world()
        self.client.force_login(self.w.student)

    def test_only_published_open_listed(self):
        for state in ("DRAFT", "PENDING_REVIEW", "RETURNED", "CLOSED"):
            make_opportunity(self.w.rep, self.w.coordinator, state=state, title=f"Hidden {state}")
        expired = make_opportunity(self.w.rep, self.w.coordinator, title="Expired")
        Opportunity.objects.filter(pk=expired.pk).update(deadline=timezone.now() - timedelta(seconds=1))
        response = self.client.get("/opportunities/")
        self.assertContains(response, "Published Intern")
        self.assertContains(response, "2 opportunities found")
        self.assertNotContains(response, "Hidden")
        self.assertNotContains(response, "Expired")

    def test_hidden_detail_is_404(self):
        draft = make_opportunity(self.w.rep, self.w.coordinator, state="DRAFT")
        self.assertEqual(self.client.get(f"/opportunities/{draft.pk}/").status_code, 404)

    def test_detail_shows_facts_in_ist_and_apply_button(self):
        response = self.client.get(f"/opportunities/{self.w.published.pk}/")
        self.assertContains(response, "Apply for this internship")
        self.assertContains(response, "IST")
        self.assertContains(response, "Year 2+")

    def test_filters(self):
        make_opportunity(self.w.rep, self.w.coordinator, title="Onsite Robotics", mode="ONSITE", location="Pune")
        self.assertContains(self.client.get("/opportunities/?mode=ONSITE"), "1 opportunity found")
        self.assertContains(self.client.get("/opportunities/?location=pune"), "Onsite Robotics")
        response = self.client.get("/opportunities/?q=other+corp")
        self.assertContains(response, "Other Org Intern")
        self.assertNotContains(response, "Published Intern")
        self.assertContains(self.client.get("/opportunities/?q=zzz"), "No published opportunities match")
