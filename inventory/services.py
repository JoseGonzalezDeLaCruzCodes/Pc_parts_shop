from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Part, StockMovement


@transaction.atomic
def apply_stock_movement(*, part, movement_type, quantity, reason="", reference="", user=None):
    """Update on-hand quantity and write a ledger row in one SQL transaction."""
    locked = Part.objects.select_for_update().get(pk=part.pk)
    before = locked.quantity

    if movement_type == StockMovement.MovementType.RECEIVE:
        after = before + quantity
    elif movement_type == StockMovement.MovementType.ISSUE:
        if quantity > before:
            raise ValidationError(
                f"Only {before} unit(s) of {locked.sku} are on the shelf."
            )
        after = before - quantity
    elif movement_type == StockMovement.MovementType.ADJUST:
        after = quantity
        quantity = abs(after - before) or 1
    else:
        raise ValidationError("Unknown movement type.")

    locked.quantity = after
    locked.save(update_fields=["quantity", "updated_at"])

    return StockMovement.objects.create(
        part=locked,
        movement_type=movement_type,
        quantity=quantity,
        quantity_before=before,
        quantity_after=after,
        reason=reason,
        reference=reference,
        created_by=user if getattr(user, "is_authenticated", False) else None,
    )
