"""FR9 queue (DT-15): every counter equals the records its link shows (AC9.2)."""

import re
from datetime import date
from unittest import mock

from django.test import TestCase

from apps.applications import services as app_services
from apps.core.testing import make_opportunity, make_placement, make_user, make_world
from apps.dashboard import queue
from apps.placements.models import Placement

STEP = {"public_reason": "r", "public_next_step": "n"}


class QueueCounterLinkTests(TestCase):
    def setUp(self):
        w = self.w = make_world()
        make_opportunity(w.rep, w.coordinator, state="PENDING_REVIEW", title="Pending one")
        extra = [make_user(f"s{i}@test.example", "STUDENT") for i in range(4)]
        app_services.apply(extra[0], w.published, statement="a")          # SUBMITTED
        under = app_services.apply(extra[1], w.published, statement="b")              # -> UNDER_REVIEW
        app_services.decide(w.coordinator, under, new_status="UNDER_REVIEW", **STEP)
        short = app_services.apply(extra[2], w.published, statement="c")              # -> SHORTLISTED
        app_services.decide(w.coordinator, short, new_status="UNDER_REVIEW", **STEP)
        app_services.decide(w.coordinator, short, new_status="SHORTLISTED", **STEP)
        declined = app_services.apply(extra[3], w.published, statement="d")           # -> DECLINED (closed)
        app_services.decide(w.coordinator, declined, new_status="UNDER_REVIEW", **STEP)
        app_services.decide(w.coordinator, declined, new_status="DECLINED", **STEP)
        self.overdue = make_placement(w)                                              # SELECTED (closed)
        Placement.objects.filter(pk=self.overdue.pk).update(start_date=date(2027, 1, 4), end_date=date(2027, 3, 1))
        self.client.force_login(w.coordinator)

    @staticmethod
    def counters(html):
        """{label: (number, link)} for each counter on the queue page."""
        return {label: (int(n), href.replace("&amp;", "&")) for href, n, label in
                re.findall(r'<a href="([^"]+)"><strong>(\d+)</strong> ([a-z -]+)</a>', html)}

    def test_each_counter_matches_its_destination(self):
        with mock.patch.object(queue, "project_today", return_value=date(2027, 1, 25)):
            html = self.client.get("/coordinator/").content.decode()
            found = self.counters(html)
            self.assertEqual(set(found), {"opportunities waiting for review", "applications waiting for a decision",
                                          "overdue check-ins"})

            count, href = found["applications waiting for a decision"]
            self.assertEqual(count, 3)  # Submitted + Under Review + Shortlisted; not Declined/Selected
            page = self.client.get(href)
            self.assertEqual(page.context["page_obj"].paginator.count, count)
            self.assertContains(page, f"{count} applications found.")

            count, href = found["overdue check-ins"]
            self.assertEqual(count, 1)
            self.assertEqual(len(self.client.get(href).context["placements"]), count)

            count, href = found["opportunities waiting for review"]
            self.assertEqual(count, 1)
            self.assertEqual(len(self.client.get(href).context["opportunities"]), count)

    def test_open_filter_excludes_decided(self):
        page = self.client.get("/coordinator/applications/?status=OPEN")
        statuses = {a.status for a in page.context["page_obj"]}
        self.assertEqual(statuses, {"SUBMITTED", "UNDER_REVIEW", "SHORTLISTED"})
        self.assertEqual(self.client.get("/coordinator/applications/?status=DECLINED")
                         .context["page_obj"].paginator.count, 1)
