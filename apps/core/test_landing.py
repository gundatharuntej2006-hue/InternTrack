"""The public landing page at / (signed out) and the role redirect (signed in)."""

from django.test import TestCase
from django.urls import reverse

from apps.core.testing import make_world


class LandingPageTests(TestCase):
    def test_signed_out_visitor_sees_landing_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "core/landing.html")
        self.assertContains(response, "Every internship, from opening to final week.")
        self.assertContains(response, reverse("accounts:login"))

    def test_signed_in_roles_still_go_to_their_home(self):
        world = make_world()
        expected = {
            world.coordinator: reverse("dashboard:queue"),
            world.student: reverse("opportunities:list"),
            world.rep: reverse("opportunities:org_list"),
        }
        for user, target in expected.items():
            with self.subTest(role=user.role):
                self.client.force_login(user)
                self.assertRedirects(self.client.get("/"), target, fetch_redirect_response=False)
