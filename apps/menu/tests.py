"""Tests for the menu catalog."""

from decimal import Decimal

from django.test import Client, TestCase
from django.urls import reverse

from apps.menu.models import Category, Food


class MenuModelTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="Pizza", slug="pizza", sort_order=1)
        self.food = Food.objects.create(
            category=self.category,
            name="Margherita Pizza",
            slug="margherita-pizza",
            price=Decimal("299.00"),
            discount=Decimal("10.00"),
            diet_type=Food.DietType.VEG,
        )

    def test_discounted_price(self):
        self.assertEqual(self.food.discounted_price, Decimal("269.10"))

    def test_is_veg(self):
        self.assertTrue(self.food.is_veg)


class MenuViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        cat = Category.objects.create(name="Burger", slug="burger", sort_order=1)
        Food.objects.create(
            category=cat,
            name="Classic Veg Burger",
            slug="classic-veg-burger",
            price=Decimal("149.00"),
            diet_type=Food.DietType.VEG,
            is_available=True,
            description="Veg patty burger",
        )

    def test_menu_list(self):
        response = self.client.get(reverse("menu:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Classic Veg Burger")

    def test_menu_filter_category(self):
        response = self.client.get(reverse("menu:list"), {"category": "burger"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Classic Veg Burger")

    def test_menu_detail(self):
        response = self.client.get(reverse("menu:detail", kwargs={"slug": "classic-veg-burger"}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Classic Veg Burger")
