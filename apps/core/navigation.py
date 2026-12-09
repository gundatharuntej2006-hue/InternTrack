"""Role home redirect and the placeholder for contract URLs not built yet."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .permissions import COORDINATOR, ORG_REP, STUDENT

ROLE_HOME = {
    STUDENT: "opportunities:list",
    COORDINATOR: "dashboard:queue",
    ORG_REP: "opportunities:org_list",
}


def home(request):
    """Public landing page when signed out; otherwise send each role to its own start page (UA-1 navigation)."""
    if not request.user.is_authenticated:
        return render(request, "core/landing.html")
    target = ROLE_HOME.get(getattr(request.user, "role", None))
    if target is None:
        return render(request, "core/no_role.html", status=403)
    return redirect(target)


@login_required
def not_built(request, *args, **kwargs):
    """Keeps {% url %} working in shared templates; 501 so nobody mistakes it for a finished page."""
    return render(request, "core/not_built.html", status=501)
