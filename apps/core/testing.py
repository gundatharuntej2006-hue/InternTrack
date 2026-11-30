"""Shared test fixtures: synthetic people and opportunities in known states.

    world = make_world()
    world.student, world.rep, world.other_rep, world.coordinator, world.published ...
"""

from datetime import timedelta
from types import SimpleNamespace

from django.utils import timezone

from apps.accounts.models import Organization, User
from apps.opportunities import services as opportunity_services
from apps.opportunities.models import Opportunity

PASSWORD = "Test-pass-2026!"


def make_user(email, role, **extra):
    extra.setdefault("name", email.split("@")[0].title())
    return User.objects.create_user(email, PASSWORD, role=role, **extra)


def opportunity_content(rep, title="Data Intern", days=5, **overrides):
    now = timezone.now()
    content = {
        "title": title, "description": "Clean data", "eligibility": "Year 2+", "mode": "REMOTE", "location": "",
        "start_date": (now + timedelta(days=days + 5)).date(), "end_date": (now + timedelta(days=days + 60)).date(),
        "deadline": now + timedelta(days=days), "mentor_id": rep.pk,
    }
    content.update(overrides)
    return content


def make_opportunity(rep, coordinator, state="PUBLISHED", **content):
    opp = opportunity_services.save_draft(Opportunity(organization_id=rep.organization_id), rep,
                                          opportunity_content(rep, **content))
    if state == "DRAFT":
        return opp
    opp = opportunity_services.submit_for_review(opp, rep)
    if state == "PENDING_REVIEW":
        return opp
    if state == "RETURNED":
        return opportunity_services.return_for_changes(opp, coordinator, "Fix it")
    opp = opportunity_services.approve(opp, coordinator)
    if state == "CLOSED":
        return opportunity_services.close(opp, coordinator, "Filled")
    return opp


def make_world():
    org = Organization.objects.create(name="Synthetic Labs")
    other_org = Organization.objects.create(name="Other Corp")
    w = SimpleNamespace(org=org, other_org=other_org)
    w.coordinator = make_user("coord@test.example", "COORDINATOR")
    w.rep = make_user("rep@test.example", "ORG_REP", organization=org)
    w.rep2 = make_user("rep2@test.example", "ORG_REP", organization=org)
    w.other_rep = make_user("other@test.example", "ORG_REP", organization=other_org)
    w.student = make_user("stu@test.example", "STUDENT", year_of_study=2)
    w.other_student = make_user("stu2@test.example", "STUDENT", year_of_study=3)
    w.published = make_opportunity(w.rep, w.coordinator, title="Published Intern")
    w.other_published = make_opportunity(w.other_rep, w.coordinator, title="Other Org Intern")
    return w


def make_placement(w, student=None, opportunity=None, goals=("Clean the survey data", "Present one finding")):
    """Drive the real FR4-FR7 services to an Active placement (mentor = opportunity.mentor)."""
    from apps.applications import services as app_services

    student, opportunity = student or w.student, opportunity or w.published
    app = app_services.apply(student, opportunity, statement="Keen")
    step = {"public_reason": "Reviewed", "public_next_step": "Wait"}
    app_services.decide(w.coordinator, app, new_status="UNDER_REVIEW", **step)
    app_services.recommend(opportunity.mentor, app, suggestion="SELECT", rationale="Good fit")
    app_services.decide(w.coordinator, app, new_status="SELECTED", goals=list(goals), **step)
    app.refresh_from_db()
    return app.placement
