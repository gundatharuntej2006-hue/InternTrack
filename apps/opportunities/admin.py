from django.contrib import admin

from .models import Opportunity, OpportunityEvent


class OpportunityEventInline(admin.TabularInline):
    model = OpportunityEvent
    extra = 0
    can_delete = False
    readonly_fields = ("from_state", "to_state", "actor", "reason", "created_at")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Opportunity)
class OpportunityAdmin(admin.ModelAdmin):
    list_display = ("title", "organization", "state", "deadline")
    list_filter = ("state", "organization")
    search_fields = ("title",)
    # State changes go through apps.opportunities.services so history stays consistent.
    readonly_fields = ("state", "approved_by", "approved_at", "return_reason", "closed_reason")
    inlines = [OpportunityEventInline]
