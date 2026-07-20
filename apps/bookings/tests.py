"""Booking form tests."""

from datetime import date, timedelta, time

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse

from apps.bookings.models import Booking
from apps.notifications.models import Notification

User = get_user_model()


class BookingViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email="guest@example.com",
            password="SecurePass123!",
            first_name="Guest",
            phone="9198919640",
        )

    def test_book_table_page_loads(self):
        response = self.client.get(reverse("bookings:book"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Book a table")
        self.assertContains(response, "No. of persons")
        self.assertContains(response, "Preferred time slot")

    def test_submit_booking(self):
        self.client.login(email="guest@example.com", password="SecurePass123!")
        booking_date = (date.today() + timedelta(days=2)).isoformat()
        response = self.client.post(
            reverse("bookings:book"),
            {
                "customer_name": "Guest User",
                "email": "guest@example.com",
                "phone": "9198919640",
                "guests": 4,
                "booking_date": booking_date,
                "booking_time": "19:00:00",
                "table_type": "window",
                "occasion": "birthday",
                "special_request": "Window seat please",
            },
        )
        self.assertEqual(response.status_code, 302)
        booking = Booking.objects.get(user=self.user)
        self.assertEqual(booking.guests, 4)
        self.assertEqual(booking.booking_time, time(19, 0))
        self.assertEqual(booking.status, Booking.Status.PENDING)
        self.assertTrue(Notification.objects.filter(user=self.user).exists())
        success = self.client.get(
            reverse("bookings:success", kwargs={"booking_number": booking.booking_number})
        )
        self.assertContains(success, "We got your booking")
