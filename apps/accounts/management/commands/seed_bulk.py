"""DT-6: volume seed for performance checks (DT-9). Synthetic data only.

    python manage.py seed_bulk                 # 100 students, 20 opportunities, 300 applications

Creates exactly 100 students, 20 published opportunities and 300 applications
under the reserved domain bulk.interntrack.example, separate from seed_demo.
Every record goes through the real services, so states, history events,
recommendations, placements and notices are all valid. Deterministic and
repeatable: a second run creates nothing new. Refuses to run with DEBUG off
unless --allow-production-like is given (all accounts share one password).

Application mix (by position): 10 Selected with placements, then for the rest
Submitted / Under Review / Shortlisted / Declined in rotation.
"""

from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import Organization, User
from apps.applications import services as app_services
from apps.applications.models import Application
from apps.opportunities import services as opp_services
from apps.opportunities.models import Opportunity

from .seed_demo import DEFAULT_PASSWORD

DOMAIN = "bulk.interntrack.example"  # .example is reserved: never a real mailbox
N_STUDENTS, N_OPPORTUNITIES, PER_STUDENT = 100, 20, 3
OFFSETS = (0, 7, 13)  # student i applies to opportunities i, i+7, i+13 (mod 20): 15 per opportunity
N_SELECTED = 10
ORGS = ["Bulk Org Alpha", "Bulk Org Beta", "Bulk Org Gamma", "Bulk Org Delta", "Bulk Org Epsilon"]
ROLES = ["Data", "Web", "Mobile", "Cloud", "QA"]
MODES = [("REMOTE", ""), ("ONSITE", "Bengaluru"), ("HYBRID", "Pune"), ("ONSITE", "Hyderabad")]
STEP = {"public_reason": "Synthetic bulk-data decision.", "public_next_step": "Synthetic next step."}


class Command(BaseCommand):
    help = "Create 100 synthetic students, 20 opportunities and 300 applications (DT-6)."

    def add_arguments(self, parser):
        parser.add_argument("--password", default=DEFAULT_PASSWORD)
        parser.add_argument("--allow-production-like", action="store_true")

    def handle(self, *args, password, allow_production_like, **options):
        if not settings.DEBUG and not allow_production_like:
            raise CommandError("seed_bulk creates accounts with a shared password. "
                               "Run it only with DEBUG=True, or pass --allow-production-like.")
        with transaction.atomic():
            coordinator, reps = self._staff(password)
            students = self._students(password)
            opportunities = self._opportunities(coordinator, reps)
            self._applications(coordinator, students, opportunities)
        counts = self.counts()
        self.stdout.write(self.style.SUCCESS(
            "Bulk data ready: {students} students, {opportunities} opportunities, {applications} applications, "
            "{placements} placements.".format(**counts)))
        self.stdout.write(f"Accounts: bulk.coordinator@{DOMAIN}, bulk.student001@{DOMAIN} ... "
                          f"bulk.student100@{DOMAIN}. Password: {password}")

    @staticmethod
    def counts():
        apps = Application.objects.filter(student__email__endswith=DOMAIN)
        return {
            "students": User.objects.filter(email__endswith=DOMAIN, role="STUDENT").count(),
            "opportunities": Opportunity.objects.filter(organization__name__in=ORGS).count(),
            "applications": apps.count(),
            "placements": apps.filter(placement__isnull=False).count(),
        }

    def _user(self, local, name, role, hashed, **extra):
        email = f"{local}@{DOMAIN}"
        user = User.objects.filter(email=email).first()
        if user is None:
            user = User(email=email, name=name, role=role, password=hashed, **extra)
            user.save()
        return user

    def _staff(self, password):
        hashed = make_password(password)  # hash once: 100+ accounts share it
        coordinator = self._user("bulk.coordinator", "Bulk Coordinator", "COORDINATOR", hashed)
        reps = []
        for i, name in enumerate(ORGS):
            org, _ = Organization.objects.get_or_create(name=name, defaults={"created_by": coordinator})
            for j in (1, 2):
                reps.append(self._user(f"bulk.rep{i + 1}{j}", f"{name} Rep {j}", "ORG_REP", hashed, organization=org))
        self._hashed = hashed
        return coordinator, reps

    def _students(self, password):
        existing = {u.email: u for u in User.objects.filter(email__endswith=DOMAIN, role="STUDENT")}
        new = []
        for i in range(1, N_STUDENTS + 1):
            email = f"bulk.student{i:03d}@{DOMAIN}"
            if email not in existing:
                new.append(User(email=email, name=f"Bulk Student {i:03d}", role="STUDENT", password=self._hashed,
                                year_of_study=1 + i % 4, program="B.Tech (synthetic)"))
        User.objects.bulk_create(new)
        return list(User.objects.filter(email__endswith=DOMAIN, role="STUDENT").order_by("email"))

    def _opportunities(self, coordinator, reps):
        result = []
        for i in range(N_OPPORTUNITIES):
            org_index = i % len(ORGS)
            rep = reps[org_index * 2 + (i // len(ORGS)) % 2]
            title = f"{ROLES[i % len(ROLES)]} Intern {i + 1:02d} (bulk)"
            opp = Opportunity.objects.filter(organization_id=rep.organization_id, title=title).first()
            if opp is None:
                mode, location = MODES[i % len(MODES)]
                now = timezone.now()
                opp = opp_services.save_draft(Opportunity(organization_id=rep.organization_id), rep, {
                    "title": title, "description": f"Synthetic bulk internship number {i + 1}.",
                    "eligibility": "Year 2 or above. Synthetic data.", "mode": mode, "location": location,
                    "deadline": now + timedelta(days=30 + i), "start_date": (now + timedelta(days=45 + i)).date(),
                    "end_date": (now + timedelta(days=120 + i)).date(), "mentor_id": rep.pk,
                })
                opp = opp_services.approve(opp_services.submit_for_review(opp, rep), coordinator)
            result.append(opp)
        return result

    def _applications(self, coordinator, students, opportunities):
        position = 0
        for s_index, student in enumerate(students):
            for k, offset in enumerate(OFFSETS):
                opp = opportunities[(s_index + offset) % N_OPPORTUNITIES]
                app = Application.objects.filter(student=student, opportunity=opp).first() or app_services.apply(
                    student, opp, statement=f"Synthetic statement {position + 1}.",
                    eligibility_answers={"year of study": str(student.year_of_study), "skills": "Python"})
                target = "SELECTED" if (k == 0 and s_index < N_SELECTED) else \
                    ("SUBMITTED", "UNDER_REVIEW", "SHORTLISTED", "DECLINED")[position % 4]
                self._advance(coordinator, app, target)
                position += 1

    def _advance(self, coordinator, app, target):
        path = {"SUBMITTED": [], "UNDER_REVIEW": ["UNDER_REVIEW"], "SHORTLISTED": ["UNDER_REVIEW", "SHORTLISTED"],
                "DECLINED": ["UNDER_REVIEW", "DECLINED"], "SELECTED": ["UNDER_REVIEW", "SELECTED"]}[target]
        for status in path:
            app.refresh_from_db()
            if status not in app.allowed_next_statuses():
                continue
            if status in ("SHORTLISTED", "SELECTED") and not app.recommendations.exists():
                app_services.recommend(app.opportunity.mentor, app, suggestion="SELECT" if status == "SELECTED"
                                       else "SHORTLIST", rationale="Synthetic recommendation.")
            goals = ["Synthetic goal one", "Synthetic goal two"] if status == "SELECTED" else ()
            app_services.decide(coordinator, app, new_status=status, goals=goals, **STEP)
