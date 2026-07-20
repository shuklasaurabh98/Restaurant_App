"""Contact form tests."""

from django.core import mail
from django.test import Client, TestCase
from django.urls import reverse

from apps.contact.models import ContactMessage


class ContactViewTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_contact_page_loads(self):
        response = self.client.get(reverse("contact:contact"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Contact us")
        self.assertContains(response, "Send a message")
        self.assertContains(response, "On the map")

    def test_submit_contact_form(self):
        response = self.client.post(
            reverse("contact:contact"),
            {
                "name": "Riya Sharma",
                "email": "riya@example.com",
                "phone": "9876543210",
                "inquiry_type": "catering",
                "subject": "Wedding catering enquiry",
                "message": "Looking for a 50-guest dinner package next month.",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            ContactMessage.objects.filter(email="riya@example.com", subject="Wedding catering enquiry").exists()
        )
        self.assertEqual(len(mail.outbox), 2)
        subjects = {m.subject for m in mail.outbox}
        self.assertTrue(any("Contact" in s for s in subjects))
        self.assertTrue(any("We got your message" in s for s in subjects))
