"""Tests for the home app."""

from django.test import Client, TestCase
from django.urls import reverse


class HomeViewTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_home_page_ok(self):
        response = self.client.get(reverse("home:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Shukla")

    def test_about_page_ok(self):
        response = self.client.get(reverse("home:about"))
        self.assertEqual(response.status_code, 200)

    def test_menu_placeholder_ok(self):
        response = self.client.get("/menu/")
        self.assertEqual(response.status_code, 200)

    def test_gallery_page_ok(self):
        response = self.client.get(reverse("home:gallery"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Dining room")
        self.assertContains(response, "gallery/")

    def test_gallery_filter_dishes(self):
        response = self.client.get(reverse("home:gallery"), {"category": "dishes"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Wood-fired pizza")

    def test_terms_and_privacy(self):
        self.assertEqual(self.client.get(reverse("home:terms")).status_code, 200)
        self.assertEqual(self.client.get(reverse("home:privacy")).status_code, 200)
        self.assertEqual(self.client.get(reverse("home:faq")).status_code, 200)
