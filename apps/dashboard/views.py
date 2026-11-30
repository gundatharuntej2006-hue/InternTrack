from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone

from apps.core.permissions import coordinator_required

from .models import Notification
from .queue import build_queue


@coordinator_required
def queue(request):
    counts, items = build_queue()
    return render(request, "dashboard/queue.html", {"counts": counts, "items": items, "nav": "queue"})


@login_required
def notices(request):
    own = Notification.objects.filter(recipient=request.user)
    if request.method == "POST" and request.POST.get("mark_all_read"):
        own.filter(read_at__isnull=True).update(read_at=timezone.now())
        return redirect("dashboard:notices")
    return render(request, "dashboard/notices.html", {"notices": own[:100], "nav": "notices"})
