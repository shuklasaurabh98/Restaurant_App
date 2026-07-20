"""Order flow tests."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from apps.menu.models import Category, Food
from apps.notifications.models import Notification
from apps.orders.models import Order
from apps.orders.services import OrderService

User = get_user_model()


@override_settings(RAZORPAY_KEY_ID="", RAZORPAY_KEY_SECRET="", DEBUG=True)
class OrderFlowTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email="eater@example.com",
            password="SecurePass123!",
            first_name="Eater",
            phone="9999999999",
        )
        self.category = Category.objects.create(name="Pizza", slug="pizza")
        self.food = Food.objects.create(
            category=self.category,
            name="Test Margherita",
            slug="test-margherita",
            price=Decimal("299.00"),
            is_available=True,
        )

    def test_place_single_item_creates_order_and_notifications(self):
        self.client.login(email="eater@example.com", password="SecurePass123!")
        response = self.client.post(
            reverse("orders:checkout_item", kwargs={"slug": self.food.slug}),
            {
                "customer_name": "Eater",
                "customer_phone": "9999999999",
                "customer_email": "eater@example.com",
                "fulfillment_type": "delivery",
                "delivery_address": "Pratapgarh UP",
                "special_instructions": "",
                "coupon_code": "",
                "payment_method": "cod",
                "quantity": 2,
            },
        )
        self.assertEqual(response.status_code, 302)
        order = Order.objects.get(user=self.user)
        self.assertEqual(order.status, Order.Status.PREPARING)
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.items.first().quantity, 2)
        self.assertTrue(Notification.objects.filter(user=self.user).exists())
        conf = self.client.get(
            reverse("orders:confirmation", kwargs={"order_number": order.order_number})
        )
        self.assertEqual(conf.status_code, 200)
        self.assertContains(conf, "We got your order")
        self.assertContains(conf, "Preparing")

    def test_online_payment_demo_flow(self):
        self.client.login(email="eater@example.com", password="SecurePass123!")
        response = self.client.post(
            reverse("orders:checkout_item", kwargs={"slug": self.food.slug}),
            {
                "customer_name": "Eater",
                "customer_phone": "9999999999",
                "customer_email": "eater@example.com",
                "fulfillment_type": "delivery",
                "delivery_address": "Pratapgarh UP",
                "special_instructions": "",
                "coupon_code": "",
                "payment_method": "online",
                "quantity": 1,
            },
        )
        self.assertEqual(response.status_code, 302)
        order = Order.objects.get(user=self.user)
        self.assertEqual(order.status, Order.Status.AWAITING_PAYMENT)
        self.assertEqual(order.payment_status, Order.PaymentStatus.PENDING)
        self.assertTrue(order.razorpay_order_id)

        pay_page = self.client.get(
            reverse("orders:payment", kwargs={"order_number": order.order_number})
        )
        self.assertEqual(pay_page.status_code, 200)
        self.assertContains(pay_page, "Complete demo payment")

        verify = self.client.post(
            reverse("orders:payment_verify", kwargs={"order_number": order.order_number}),
            {"demo": "1"},
        )
        self.assertEqual(verify.status_code, 200)
        data = verify.json()
        self.assertTrue(data["ok"])
        order.refresh_from_db()
        self.assertEqual(order.payment_status, Order.PaymentStatus.PAID)
        self.assertEqual(order.status, Order.Status.PREPARING)

    def test_order_service_status_messages(self):
        order = OrderService.place_single_item(
            user=self.user,
            food=self.food,
            quantity=1,
            customer_name="Eater",
            customer_phone="9999999999",
            delivery_address="Home",
        )
        self.assertEqual(order.status_history.count(), 3)
        self.assertGreaterEqual(Notification.objects.filter(user=self.user).count(), 3)
