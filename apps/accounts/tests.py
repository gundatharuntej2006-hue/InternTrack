"""DT-3 / DT-4: account model, role/organization rule and migration state."""

from io import StringIO

from django.contrib.auth import authenticate, get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Organization

User = get_user_model()


class UserModelTests(TestCase):
    def setUp(self):
        self.org = Organization.objects.create(name="Synthetic Labs")

    def test_custom_user_model_is_active(self):
        self.assertEqual(User._meta.label, "accounts.User")
        self.assertEqual(User.USERNAME_FIELD, "email")

    def test_three_roles_can_be_created_and_authenticate(self):
        users = [
            User.objects.create_user("s@example.edu", "pw-Strong-123", name="Stu", role="STUDENT", year_of_study=2),
            User.objects.create_user("c@example.edu", "pw-Strong-123", name="Coord", role="COORDINATOR"),
            User.objects.create_user("r@example.edu", "pw-Strong-123", name="Rep", role="ORG_REP",
                                     organization=self.org),
        ]
        for user in users:
            with self.subTest(role=user.role):
                self.assertEqual(authenticate(email=user.email, password="pw-Strong-123"), user)
                self.assertNotEqual(user.password, "pw-Strong-123")  # hashed
        self.assertIsNone(authenticate(email="s@example.edu", password="wrong"))

    def test_email_is_normalised_and_unique(self):
        User.objects.create_user("Mixed@Example.EDU", "x", name="A", role="STUDENT")
        self.assertTrue(User.objects.filter(email="mixed@example.edu").exists())
        with self.assertRaises(ValidationError):
            User.objects.create_user("mixed@example.edu", "x", name="B", role="STUDENT")

    def test_org_rep_requires_organization(self):
        with self.assertRaises(ValidationError):
            User.objects.create_user("r2@example.edu", "x", name="Rep", role="ORG_REP")

    def test_non_rep_cannot_have_organization(self):
        with self.assertRaises(ValidationError):
            User.objects.create_user("s2@example.edu", "x", name="Stu", role="STUDENT", organization=self.org)

    def test_database_enforces_org_rule_even_without_full_clean(self):
        student = User.objects.create_user("s3@example.edu", "x", name="Stu", role="STUDENT")
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.filter(pk=student.pk).update(organization=self.org)

    def test_superuser_defaults_to_coordinator(self):
        admin = User.objects.create_superuser("admin@example.edu", "x")
        self.assertTrue(admin.is_staff and admin.is_superuser)
        self.assertEqual(admin.role, "COORDINATOR")


class MigrationStateTests(TestCase):
    def test_models_and_migrations_are_in_sync(self):
        out = StringIO()
        call_command("makemigrations", "--check", "--dry-run", stdout=out)
        self.assertIn("No changes detected", out.getvalue())
