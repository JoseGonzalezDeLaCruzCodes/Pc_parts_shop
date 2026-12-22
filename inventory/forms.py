from django import forms

from .models import Brand, Category, Part, StockMovement, Supplier


class PartForm(forms.ModelForm):
    class Meta:
        model = Part
        fields = [
            "sku",
            "name",
            "category",
            "brand",
            "supplier",
            "specs",
            "description",
            "unit_cost",
            "unit_price",
            "quantity",
            "reorder_level",
            "bin_location",
            "is_active",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["quantity"].disabled = True
            self.fields["quantity"].help_text = (
                "On-hand quantity changes through receive, issue, or adjust."
            )


class StockMovementForm(forms.Form):
    movement_type = forms.ChoiceField(choices=StockMovement.MovementType.choices)
    quantity = forms.IntegerField(min_value=1)
    reason = forms.CharField(max_length=200, required=False)
    reference = forms.CharField(max_length=80, required=False)

    def __init__(self, *args, part=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.part = part
        self.fields["movement_type"].label = "Action"
        self.fields["quantity"].help_text = (
            "For Adjust, enter the counted on-hand quantity."
        )

    def clean(self):
        cleaned = super().clean()
        movement_type = cleaned.get("movement_type")
        quantity = cleaned.get("quantity")
        if (
            self.part
            and movement_type == StockMovement.MovementType.ISSUE
            and quantity
            and quantity > self.part.quantity
        ):
            self.add_error(
                "quantity",
                f"Only {self.part.quantity} unit(s) are on the shelf.",
            )
        return cleaned


class PartFilterForm(forms.Form):
    q = forms.CharField(required=False, label="Search")
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        empty_label="All categories",
    )
    brand = forms.ModelChoiceField(
        queryset=Brand.objects.all(),
        required=False,
        empty_label="All brands",
    )
    stock = forms.ChoiceField(
        required=False,
        choices=[
            ("", "Any stock level"),
            ("low", "At or below reorder"),
            ("out", "Out of stock"),
        ],
    )
    supplier = forms.ModelChoiceField(
        queryset=Supplier.objects.all(),
        required=False,
        empty_label="All suppliers",
    )
