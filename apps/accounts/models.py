"""UA-2 D1: User and Organization.

Email is the login name. Role and organization are server-trusted values set
by the coordinator (or the seed command), never by a form the user submits.
An ORG_REP account is also the mentor role (UA-2 open question 1).
"""

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class Organization(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        INACTIVE = "INACTIVE", "Inactive"

    name = models.CharField(max_length=150, unique=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    # Nullable so the very first organization can be seeded before any coordinator exists.
    created_by = models.ForeignKey(
        "accounts.User", null=True, blank=True, on_delete=models.PROTECT, related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra):
        if not email:
            raise ValueError("An email address is required.")
        user = self.model(email=self.normalize_email(email).lower(), **extra)
        user.set_password(password)
        user.full_clean(exclude=["password"])
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("role", User.Role.COORDINATOR)
        extra.setdefault("name", "Administrator")
        return self._create_user(email, password, **extra)


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "STUDENT", "Student"
        COORDINATOR = "COORDINATOR", "Coordinator"
        ORG_REP = "ORG_REP", "Organization representative"

    username = None
    first_name = None
    last_name = None
    email = models.EmailField("email address", unique=True)
    name = models.CharField(max_length=120)
    role = models.CharField(max_length=12, choices=Role.choices)
    organization = models.ForeignKey(
        Organization, null=True, blank=True, on_delete=models.PROTECT, related_name="members",
    )
    year_of_study = models.PositiveSmallIntegerField(null=True, blank=True)
    program = models.CharField(max_length=120, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name"]

    objects = UserManager()

    class Meta:
        ordering = ["name"]
        constraints = [
            # "required if ORG_REP, empty otherwise" (UA-2 D1), enforced by PostgreSQL too.
            models.CheckConstraint(
                name="user_org_only_for_org_rep",
                condition=(Q(role="ORG_REP", organization__isnull=False)
                           | (~Q(role="ORG_REP") & Q(organization__isnull=True))),
            ),
        ]

    def __str__(self):
        return f"{self.name} <{self.email}>"

    def get_full_name(self):
        return self.name

    def get_short_name(self):
        return self.name

    def clean(self):
        super().clean()
        if self.role == self.Role.ORG_REP and not self.organization_id:
            raise ValidationError({"organization": "An organization representative needs an organization."})
        if self.role != self.Role.ORG_REP and self.organization_id:
            raise ValidationError({"organization": "Only organization representatives belong to an organization."})

    @property
    def is_student(self):
        return self.role == self.Role.STUDENT

    @property
    def is_coordinator(self):
        return self.role == self.Role.COORDINATOR

    @property
    def is_org_rep(self):
        return self.role == self.Role.ORG_REP
