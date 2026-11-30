"""UA-2 D4: Placement, LearningGoal, CheckIn and Feedback.

Database constraints back the rules that must hold even under concurrency:
one placement per application, at most one ACTIVE placement per student,
one check-in per placement per week, one feedback per check-in.
The 2-3 goal count, goal ownership and mentor assignment are checked in the
selection / check-in services because they span rows.
"""

from django.conf import settings
from django.db import models
from django.db.models import F, Q


class Placement(models.Model):
    class State(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        COMPLETED = "COMPLETED", "Completed"

    application = models.OneToOneField(
        "applications.Application", on_delete=models.PROTECT, related_name="placement",
    )
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="placements")
    mentor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="mentored_placements")
    start_date = models.DateField()
    end_date = models.DateField()
    state = models.CharField(max_length=10, choices=State.choices, default=State.ACTIVE)
    completed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+",
    )
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["student"], condition=Q(state="ACTIVE"), name="one_active_placement_per_student",
            ),
            models.CheckConstraint(name="placement_start_before_end", condition=Q(start_date__lte=F("end_date"))),
        ]

    def __str__(self):
        return f"{self.student} @ {self.application.opportunity}"

    @property
    def opportunity(self):
        return self.application.opportunity


class LearningGoal(models.Model):
    placement = models.ForeignKey(Placement, on_delete=models.CASCADE, related_name="goals")
    position = models.PositiveSmallIntegerField()
    text = models.CharField(max_length=200)

    class Meta:
        ordering = ["placement", "position"]
        constraints = [
            models.UniqueConstraint(fields=["placement", "position"], name="unique_goal_position"),
            models.CheckConstraint(name="goal_position_1_to_3", condition=Q(position__gte=1, position__lte=3)),
        ]

    def __str__(self):
        return self.text


class CheckIn(models.Model):
    placement = models.ForeignKey(Placement, on_delete=models.PROTECT, related_name="checkins")
    goal = models.ForeignKey(LearningGoal, on_delete=models.PROTECT, related_name="checkins")
    week_start = models.DateField(help_text="Monday of the week, project timezone")
    accomplishment = models.TextField(max_length=1000)
    blocker = models.TextField(max_length=1000, blank=True)
    next_step = models.TextField(max_length=1000)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-week_start", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["placement", "week_start"], name="one_checkin_per_week"),
        ]

    def __str__(self):
        return f"{self.placement_id} week of {self.week_start}"


class Feedback(models.Model):
    checkin = models.OneToOneField(CheckIn, on_delete=models.PROTECT, related_name="feedback")
    mentor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    comment = models.TextField(max_length=1000)
    responded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-responded_at"]
        verbose_name_plural = "feedback"

    def __str__(self):
        return f"Feedback on {self.checkin_id}"
