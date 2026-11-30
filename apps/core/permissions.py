"""Server-side role and ownership checks (UA-2 section 5 permission matrix).

Default deny. A user asking for a page outside their role, or for another
user's / organization's object, gets 404 "Page not found." so the object's
existence is not revealed (UA-3 error table). Identity always comes from
request.user, never from submitted IDs.
"""

from functools import wraps

from django.contrib.auth.decorators import login_required
from django.http import Http404

STUDENT = "STUDENT"
COORDINATOR = "COORDINATOR"
ORG_REP = "ORG_REP"


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(request, *args, **kwargs):
            if getattr(request.user, "role", None) not in roles:
                raise Http404("Page not found.")
            return view(request, *args, **kwargs)
        return wrapped
    return decorator


student_required = role_required(STUDENT)
coordinator_required = role_required(COORDINATOR)
org_rep_required = role_required(ORG_REP)


def opportunities_for(user, queryset=None):
    """Opportunities this user may see. Students see only published + open."""
    from apps.opportunities.models import Opportunity
    from apps.opportunities.services import student_visible

    qs = Opportunity.objects.all() if queryset is None else queryset
    if user.role == COORDINATOR:
        return qs
    if user.role == ORG_REP and user.organization_id:
        return qs.filter(organization_id=user.organization_id)
    if user.role == STUDENT:
        return student_visible(qs)
    return qs.none()


def applications_for(user, queryset=None):
    from apps.applications.models import Application

    qs = Application.objects.all() if queryset is None else queryset
    if user.role == COORDINATOR:
        return qs
    if user.role == ORG_REP and user.organization_id:
        return qs.filter(opportunity__organization_id=user.organization_id)
    if user.role == STUDENT:
        return qs.filter(student=user)
    return qs.none()


def placements_for(user, queryset=None):
    """Mentor access is by assignment, not by organization membership."""
    from apps.placements.models import Placement

    qs = Placement.objects.all() if queryset is None else queryset
    if user.role == COORDINATOR:
        return qs
    if user.role == ORG_REP:
        return qs.filter(mentor=user)
    if user.role == STUDENT:
        return qs.filter(student=user)
    return qs.none()
