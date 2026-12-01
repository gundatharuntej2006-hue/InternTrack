from zoneinfo import ZoneInfo

from django.conf import settings
from django.utils import timezone


class DisplayTimeZoneMiddleware:
    """Show and parse form times in the project display zone (IST, KAN-18).

    Values are still stored as aware UTC instants; this only changes how
    templates render them and how naive form input is interpreted.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        self.zone = ZoneInfo(settings.DISPLAY_TIME_ZONE)

    def __call__(self, request):
        with timezone.override(self.zone):
            return self.get_response(request)
