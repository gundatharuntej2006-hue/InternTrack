from django.contrib import admin

from .models import CheckIn, Feedback, LearningGoal, Placement


class LearningGoalInline(admin.TabularInline):
    model = LearningGoal
    extra = 0


@admin.register(Placement)
class PlacementAdmin(admin.ModelAdmin):
    list_display = ("student", "mentor", "state", "start_date", "end_date")
    list_filter = ("state",)
    inlines = [LearningGoalInline]


admin.site.register(CheckIn)
admin.site.register(Feedback)
