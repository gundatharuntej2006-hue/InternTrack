"""Create a synthetic demo dataset (no real people or organizations).

    python manage.py seed_demo                 # uses the default demo password
    python manage.py seed_demo --password X    # choose the password for all demo accounts

Safe to run repeatedly: existing demo records are reused, nothing is deleted.
Records are created through the real services so every state has its event
history. Refuses to run with DEBUG off unless --allow-production-like is given,
because every demo account shares one known password.
"""

from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Organization, User
from apps.applications import services as application_services
from apps.applications.models import Application, Recommendation
from apps.opportunities import services as opportunity_services
from apps.opportunities.models import Opportunity
from apps.placements import services as placement_services
from apps.placements.models import Placement

DEFAULT_PASSWORD = "demo-InternTrack-2026"
DOMAIN = "demo.interntrack.example"  # .example is reserved: never a real mailbox

ORGS = ["Northwind Analytics (synthetic)", "Lumen Robotics (synthetic)"]
COORDINATOR = ("coordinator", "Asha Coordinator")
REPS = [("ravi.rep", "Ravi Rep", 0), ("meera.rep", "Meera Rep", 0), ("kiran.rep", "Kiran Rep", 1)]
STUDENTS = [("student1", "Priya Student", 2), ("student2", "Arjun Student", 3),
            ("student3", "Neha Student", 2), ("student4", "Vikram Student", 4)]


class Command(BaseCommand):
    help = "Create synthetic demo accounts, opportunities and applications."

    def add_arguments(self, parser):
        parser.add_argument("--password", default=DEFAULT_PASSWORD)
        parser.add_argument("--allow-production-like", action="store_true",
                            help="Run even when DEBUG is False.")

    def handle(self, *args, password, allow_production_like, **options):
        if not settings.DEBUG and not allow_production_like:
            raise CommandError("seed_demo creates accounts with a shared password. "
                               "Run it only with DEBUG=True, or pass --allow-production-like.")
        with transaction.atomic():
            people = self._people(password)
            self._opportunities(people)
        self.stdout.write(self.style.SUCCESS("Demo data ready. Sign in at /login/ with any of:"))
        for user in User.objects.filter(email__endswith=DOMAIN).order_by("role", "email"):
            self.stdout.write(f"  {user.get_role_display():<28} {user.email}")
        self.stdout.write(f"Password for all demo accounts: {password}")

    def _user(self, local, name, role, password, **extra):
        email = f"{local}@{DOMAIN}"
        user = User.objects.filter(email=email).first()
        if user is None:
            user = User.objects.create_user(email, password, name=name, role=role, **extra)
        return user

    def _people(self, password):
        coordinator = self._user(*COORDINATOR, "COORDINATOR", password)
        orgs = []
        for name in ORGS:
            org, _ = Organization.objects.get_or_create(name=name, defaults={"created_by": coordinator})
            orgs.append(org)
        reps = [self._user(local, name, "ORG_REP", password, organization=orgs[i]) for local, name, i in REPS]
        students = [self._user(local, name, "STUDENT", password, year_of_study=year, program="B.Tech (demo)")
                    for local, name, year in STUDENTS]
        return {"coordinator": coordinator, "orgs": orgs, "reps": reps, "students": students}

    def _opportunity(self, org, rep, title, target_state, coordinator, days_open=21, **fields):
        existing = Opportunity.objects.filter(organization=org, title=title).first()
        if existing:
            return existing
        today = timezone.localdate()
        content = {
            "title": title, "mode": "HYBRID", "location": "Bengaluru",
            "description": f"Synthetic demo internship: {title}.",
            "eligibility": "Year 2 or above. Demo data only.",
            "start_date": today + timedelta(days=days_open + 7), "end_date": today + timedelta(days=days_open + 70),
            "deadline": timezone.now() + timedelta(days=days_open), "mentor_id": rep.pk,
        }
        content.update(fields)
        opp = opportunity_services.save_draft(Opportunity(organization=org), rep, content)
        if target_state == "DRAFT":
            return opp
        opp = opportunity_services.submit_for_review(opp, rep)
        if target_state == "RETURNED":
            return opportunity_services.return_for_changes(opp, coordinator, "Add the weekly hours and stipend.")
        if target_state == "PUBLISHED":
            return opportunity_services.approve(opp, coordinator)
        return opp

    def _opportunities(self, p):
        c, (north, lumen), (ravi, meera, kiran), students = p["coordinator"], p["orgs"], p["reps"], p["students"]
        data = self._opportunity(north, ravi, "Data Analyst Intern", "PUBLISHED", c, mode="REMOTE", location="")
        self._opportunity(north, meera, "Dashboard Design Intern", "PENDING_REVIEW", c)
        robotics = self._opportunity(lumen, kiran, "Robotics Software Intern", "PUBLISHED", c, days_open=10)
        self._opportunity(lumen, kiran, "Embedded Firmware Intern", "RETURNED", c)
        self._opportunity(north, ravi, "Marketing Analytics Intern (draft)", "DRAFT", c)

        def ensure_application(student, opp, statement):
            app = Application.objects.filter(student=student, opportunity=opp).first()
            return app or application_services.apply(
                student, opp, statement=statement,
                eligibility_answers={"year of study": str(student.year_of_study), "skills": "Python, SQL"})

        a1 = ensure_application(students[0], data, "I enjoy turning messy data into clear answers.")
        ensure_application(students[1], data, "I have built dashboards for two college clubs.")
        a3 = ensure_application(students[2], robotics, "I programmed our robotics club's line follower.")
        if not Recommendation.objects.filter(application=a1).exists():
            application_services.recommend(ravi, a1, suggestion="SHORTLIST",
                                           rationale="Strong statement; good SQL basics.")
        if not Recommendation.objects.filter(application=a3).exists():
            application_services.recommend(kiran, a3, suggestion="SELECT",
                                           rationale="Relevant robotics experience.")
        # Ready for a live coordinator decision (Select needs the recommendation above).
        self._move(c, a3, "UNDER_REVIEW", "Your statement matches the role.", "Wait for the coordinator's decision.")
        self._running_placement(c, ravi, students[3], data)

    @staticmethod
    def _move(coordinator, app, status, reason, next_step, **extra):
        if status in app.allowed_next_statuses():
            application_services.decide(coordinator, app, new_status=status, public_reason=reason,
                                        public_next_step=next_step, **extra)

    def _running_placement(self, coordinator, mentor, student, opp):
        """A placement that started three weeks ago: one week with check-in + feedback, one week overdue."""
        if Placement.objects.filter(student=student).exists():
            return
        app = Application.objects.filter(student=student, opportunity=opp).first() or application_services.apply(
            student, opp, statement="I analysed placement data for my department.",
            eligibility_answers={"year of study": str(student.year_of_study), "skills": "Python, pandas"})
        self._move(coordinator, app, "UNDER_REVIEW", "Strong analysis background.", "Wait for the decision.")
        if not app.recommendations.exists():
            application_services.recommend(mentor, app, suggestion="SELECT", rationale="Best pandas skills.")
        app.refresh_from_db()
        self._move(coordinator, app, "SELECTED", "Selected after the organization's recommendation.",
                   "Open your placement and review your learning goals.", internal_note="Demo: top of shortlist.",
                   goals=["Clean the monthly sales data", "Build one weekly KPI dashboard",
                          "Present findings to the team"])
        app.refresh_from_db()
        placement = app.placement
        this_monday = placement_services.week_start(placement_services.project_today())
        start = this_monday - timedelta(weeks=3)
        Placement.objects.filter(pk=placement.pk).update(start_date=start, end_date=start + timedelta(weeks=10))
        note = placement_services.submit_checkin(
            student, today=start + timedelta(weeks=1), goal_id=placement.goals.first().pk,
            accomplishment="Cleaned January and February sales files.", blocker="Missing region codes.",
            next_step="Ask the team for the region code list.")
        placement_services.give_feedback(mentor, note, comment="Good progress. I sent you the region list.")
