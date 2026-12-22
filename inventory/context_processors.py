from .models import Category, Part
from django.db.models import F


def shop_nav(request):
    if not request.user.is_authenticated:
        return {}
    return {
        "nav_categories": Category.objects.all(),
        "nav_low_stock_count": Part.objects.filter(
            is_active=True, quantity__lte=F("reorder_level")
        ).count(),
    }
