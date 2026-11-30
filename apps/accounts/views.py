from django.contrib.auth.views import LoginView, LogoutView

from . import ratelimit
from .forms import LoginForm


class RateLimitedLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        ratelimit.clear(self.request, form.cleaned_data["username"])
        return super().form_valid(form)


class SignOutView(LogoutView):
    """POST only (Django 5): a link or image cannot sign a user out."""
