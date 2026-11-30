from django.contrib import admin

from .models import Application, Recommendation, StatusEvent


class StatusEventInline(admin.TabularInline):
    model = StatusEvent
    extra = 0
    can_delete = False
    readonly_fields = ("from_status", "to_status", "actor", "public_reason", "public_next_step",
                       "internal_note", "created_at")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("student", "opportunity", "status", "submitted_at")
    list_filter = ("status",)
    readonly_fields = ("status", "public_next_step")
    inlines = [StatusEventInline]


@admin.register(Recommendation)
class RecommendationAdmin(admin.ModelAdmin):
    list_display = ("application", "suggestion", "representative", "created_at")
