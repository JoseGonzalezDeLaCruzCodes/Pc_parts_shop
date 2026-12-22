from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True, blank=True)
    description = models.TextField(blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name_plural = "categories"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Brand(models.Model):
    name = models.CharField(max_length=80, unique=True)
    website = models.URLField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Supplier(models.Model):
    name = models.CharField(max_length=120, unique=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Part(models.Model):
    sku = models.CharField("SKU", max_length=40, unique=True)
    name = models.CharField(max_length=160)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="parts"
    )
    brand = models.ForeignKey(
        Brand, on_delete=models.PROTECT, related_name="parts"
    )
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.SET_NULL,
        related_name="parts",
        null=True,
        blank=True,
    )
    description = models.TextField(blank=True)
    specs = models.CharField(
        max_length=240,
        blank=True,
        help_text="Short spec line, e.g. AM5 / 8 cores / 5.0 GHz",
    )
    unit_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    quantity = models.PositiveIntegerField(default=0)
    reorder_level = models.PositiveIntegerField(default=3)
    bin_location = models.CharField(
        max_length=20,
        blank=True,
        help_text="Shelf bin, e.g. A-12",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category__sort_order", "name"]
        indexes = [
            models.Index(fields=["sku"]),
            models.Index(fields=["quantity", "reorder_level"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return f"{self.sku} · {self.name}"

    def get_absolute_url(self):
        return reverse("inventory:part_detail", args=[self.pk])

    @property
    def is_low_stock(self):
        return self.quantity <= self.reorder_level

    @property
    def stock_value(self):
        return self.unit_cost * self.quantity

    @property
    def margin(self):
        return self.unit_price - self.unit_cost


class StockMovement(models.Model):
    class MovementType(models.TextChoices):
        RECEIVE = "IN", "Receive"
        ISSUE = "OUT", "Issue"
        ADJUST = "ADJ", "Adjust"

    part = models.ForeignKey(
        Part, on_delete=models.CASCADE, related_name="movements"
    )
    movement_type = models.CharField(max_length=3, choices=MovementType.choices)
    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        help_text="Units moved. For adjustments this is the counted on-hand quantity.",
    )
    quantity_before = models.PositiveIntegerField()
    quantity_after = models.PositiveIntegerField()
    reason = models.CharField(max_length=200, blank=True)
    reference = models.CharField(
        max_length=80,
        blank=True,
        help_text="PO, invoice, or ticket number",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_movements",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_movement_type_display()} {self.quantity} × {self.part.sku}"
