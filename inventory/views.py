from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from .forms import PartFilterForm, PartForm, StockMovementForm
from .models import Category, Part, StockMovement
from .queries import (
    dashboard_totals,
    low_stock_parts,
    recent_movements,
    stock_value_by_category,
)
from .services import apply_stock_movement


@login_required
def dashboard(request):
    return render(
        request,
        "inventory/dashboard.html",
        {
            "totals": dashboard_totals(),
            "low_stock": low_stock_parts(),
            "by_category": stock_value_by_category(),
            "movements": recent_movements(),
        },
    )


@login_required
def part_list(request):
    form = PartFilterForm(request.GET or None)
    parts = Part.objects.select_related("category", "brand", "supplier").filter(
        is_active=True
    )

    if form.is_valid():
        q = form.cleaned_data.get("q")
        category = form.cleaned_data.get("category")
        brand = form.cleaned_data.get("brand")
        supplier = form.cleaned_data.get("supplier")
        stock = form.cleaned_data.get("stock")

        if q:
            parts = parts.filter(
                Q(sku__icontains=q)
                | Q(name__icontains=q)
                | Q(specs__icontains=q)
                | Q(bin_location__icontains=q)
            )
        if category:
            parts = parts.filter(category=category)
        if brand:
            parts = parts.filter(brand=brand)
        if supplier:
            parts = parts.filter(supplier=supplier)
        if stock == "low":
            from django.db.models import F

            parts = parts.filter(quantity__lte=F("reorder_level"))
        elif stock == "out":
            parts = parts.filter(quantity=0)

    return render(
        request,
        "inventory/part_list.html",
        {"form": form, "parts": parts, "part_count": parts.count()},
    )


@login_required
def part_detail(request, pk):
    part = get_object_or_404(
        Part.objects.select_related("category", "brand", "supplier"), pk=pk
    )
    movements = part.movements.select_related("created_by")[:25]
    return render(
        request,
        "inventory/part_detail.html",
        {"part": part, "movements": movements},
    )


@login_required
@require_http_methods(["GET", "POST"])
def part_create(request):
    form = PartForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        part = form.save()
        if part.quantity:
            StockMovement.objects.create(
                part=part,
                movement_type=StockMovement.MovementType.ADJUST,
                quantity=part.quantity,
                quantity_before=0,
                quantity_after=part.quantity,
                reason="Opening count",
                created_by=request.user,
            )
        messages.success(request, f"{part.sku} added to inventory.")
        return redirect(part)
    return render(
        request,
        "inventory/part_form.html",
        {"form": form, "title": "Add a part"},
    )


@login_required
@require_http_methods(["GET", "POST"])
def part_edit(request, pk):
    part = get_object_or_404(Part, pk=pk)
    form = PartForm(request.POST or None, instance=part)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"{part.sku} saved.")
        return redirect(part)
    return render(
        request,
        "inventory/part_form.html",
        {"form": form, "title": f"Edit {part.sku}", "part": part},
    )


@login_required
@require_http_methods(["GET", "POST"])
def stock_move(request, pk):
    part = get_object_or_404(Part, pk=pk)
    initial_type = request.GET.get("type", StockMovement.MovementType.RECEIVE)
    form = StockMovementForm(
        request.POST or None,
        part=part,
        initial={"movement_type": initial_type},
    )
    if request.method == "POST" and form.is_valid():
        try:
            movement = apply_stock_movement(
                part=part,
                movement_type=form.cleaned_data["movement_type"],
                quantity=form.cleaned_data["quantity"],
                reason=form.cleaned_data["reason"],
                reference=form.cleaned_data["reference"],
                user=request.user,
            )
        except ValidationError as exc:
            form.add_error(None, exc.messages[0] if exc.messages else str(exc))
        else:
            messages.success(
                request,
                f"{part.sku} is now at {movement.quantity_after} on hand.",
            )
            return redirect(part)
    return render(
        request,
        "inventory/stock_form.html",
        {"form": form, "part": part},
    )


@login_required
def category_list(request):
    categories = Category.objects.prefetch_related("parts")
    return render(
        request,
        "inventory/category_list.html",
        {"categories": categories, "by_category": stock_value_by_category()},
    )


@login_required
def movement_list(request):
    movements = StockMovement.objects.select_related("part", "created_by")[:100]
    return render(
        request,
        "inventory/movement_list.html",
        {"movements": movements},
    )
