from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from inventory.models import Brand, Category, Part, StockMovement
from inventory.queries import dashboard_totals, low_stock_parts
from inventory.services import apply_stock_movement


class InventoryTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="tester", password="pass12345"
        )
        self.category = Category.objects.create(name="CPU", sort_order=1)
        self.brand = Brand.objects.create(name="AMD")
        self.part = Part.objects.create(
            sku="CPU-TEST-1",
            name="Test CPU",
            category=self.category,
            brand=self.brand,
            unit_cost=Decimal("100.00"),
            unit_price=Decimal("140.00"),
            quantity=5,
            reorder_level=2,
            bin_location="A-01",
        )

    def test_receive_increases_quantity(self):
        movement = apply_stock_movement(
            part=self.part,
            movement_type=StockMovement.MovementType.RECEIVE,
            quantity=3,
            user=self.user,
        )
        self.part.refresh_from_db()
        self.assertEqual(self.part.quantity, 8)
        self.assertEqual(movement.quantity_after, 8)

    def test_issue_cannot_exceed_on_hand(self):
        with self.assertRaises(ValidationError):
            apply_stock_movement(
                part=self.part,
                movement_type=StockMovement.MovementType.ISSUE,
                quantity=9,
                user=self.user,
            )
        self.part.refresh_from_db()
        self.assertEqual(self.part.quantity, 5)

    def test_low_stock_sql_finds_part_at_reorder_level(self):
        self.part.quantity = 2
        self.part.save(update_fields=["quantity"])
        rows = low_stock_parts()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["sku"], "CPU-TEST-1")
        totals = dashboard_totals()
        self.assertEqual(totals["low_stock_count"], 1)

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("inventory:dashboard"))
        self.assertEqual(response.status_code, 302)
        self.client.login(username="tester", password="pass12345")
        response = self.client.get(reverse("inventory:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "On the shelf")
