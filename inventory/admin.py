from django.contrib import admin

from .models import Brand, Category, Part, StockMovement, Supplier


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "sort_order")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ("name", "website")
    search_fields = ("name",)


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "phone")
    search_fields = ("name", "email")


@admin.register(Part)
class PartAdmin(admin.ModelAdmin):
    list_display = (
        "sku",
        "name",
        "category",
        "brand",
        "quantity",
        "reorder_level",
        "bin_location",
        "unit_price",
        "is_active",
    )
    list_filter = ("category", "brand", "is_active")
    search_fields = ("sku", "name", "specs", "bin_location")
    autocomplete_fields = ("category", "brand", "supplier")


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "part",
        "movement_type",
        "quantity",
        "quantity_before",
        "quantity_after",
        "reference",
        "created_by",
    )
    list_filter = ("movement_type",)
    search_fields = ("part__sku", "part__name", "reference", "reason")
    readonly_fields = (
        "part",
        "movement_type",
        "quantity",
        "quantity_before",
        "quantity_after",
        "reason",
        "reference",
        "created_by",
        "created_at",
    )
