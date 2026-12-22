from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from inventory.models import Brand, Category, Part, StockMovement, Supplier
from inventory.services import apply_stock_movement


CATEGORIES = [
    ("CPU", "Processors", 1),
    ("GPU", "Graphics cards", 2),
    ("Motherboard", "Mainboards", 3),
    ("Memory", "RAM kits", 4),
    ("Storage", "SSDs and HDDs", 5),
    ("Power Supply", "PSUs", 6),
    ("Case", "Chassis", 7),
    ("Cooling", "Air and liquid coolers", 8),
]

BRANDS = [
    "AMD",
    "Intel",
    "NVIDIA",
    "ASUS",
    "MSI",
    "Corsair",
    "Samsung",
    "Seagate",
    "Noctua",
    "Fractal Design",
    "be quiet!",
    "G.Skill",
]

SUPPLIERS = [
    ("Northbridge Distribution", "orders@northbridge.example", "555-0142"),
    ("Lane Supply Co.", "buying@lanesupply.example", "555-0198"),
]

PARTS = [
    # sku, name, category, brand, supplier, specs, cost, price, qty, reorder, bin
    ("CPU-AMD-7600", "Ryzen 5 7600", "CPU", "AMD", 0, "AM5 / 6 cores / 5.1 GHz", "149.00", "199.00", 8, 3, "A-01"),
    ("CPU-AMD-7800X3D", "Ryzen 7 7800X3D", "CPU", "AMD", 0, "AM5 / 8 cores / 3D V-Cache", "329.00", "399.00", 4, 2, "A-02"),
    ("CPU-INT-14600K", "Core i5-14600K", "CPU", "Intel", 0, "LGA1700 / 14 cores", "219.00", "279.00", 2, 3, "A-03"),
    ("GPU-NV-4070S", "GeForce RTX 4070 Super", "GPU", "NVIDIA", 1, "12 GB GDDR6X", "529.00", "629.00", 3, 2, "B-01"),
    ("GPU-NV-4060", "GeForce RTX 4060", "GPU", "ASUS", 1, "8 GB GDDR6 / Dual", "269.00", "319.00", 6, 3, "B-02"),
    ("MB-ASUS-B650", "TUF Gaming B650-Plus", "Motherboard", "ASUS", 0, "AM5 / ATX / DDR5", "159.00", "199.00", 5, 2, "C-01"),
    ("MB-MSI-Z790", "MAG Z790 Tomahawk", "Motherboard", "MSI", 0, "LGA1700 / ATX / DDR5", "219.00", "269.00", 1, 2, "C-02"),
    ("RAM-GSK-32D5", "Trident Z5 32GB DDR5-6000", "Memory", "G.Skill", 1, "2x16 GB / CL30", "89.00", "119.00", 11, 4, "D-01"),
    ("RAM-COR-32D5", "Vengeance 32GB DDR5-5600", "Memory", "Corsair", 1, "2x16 GB / CL36", "79.00", "109.00", 7, 4, "D-02"),
    ("SSD-SAM-9901T", "990 EVO 1TB NVMe", "Storage", "Samsung", 0, "PCIe 4.0 / 5000 MB/s", "69.00", "94.00", 14, 5, "E-01"),
    ("SSD-SAM-9902T", "990 PRO 2TB NVMe", "Storage", "Samsung", 0, "PCIe 4.0 / 7450 MB/s", "149.00", "189.00", 4, 3, "E-02"),
    ("HDD-SEA-4TB", "BarraCuda 4TB", "Storage", "Seagate", 1, "3.5 in / 5400 RPM", "69.00", "89.00", 0, 2, "E-08"),
    ("PSU-COR-750", "RM750e 750W", "Power Supply", "Corsair", 0, "80+ Gold / ATX 3.0", "89.00", "119.00", 5, 2, "F-01"),
    ("PSU-BEQ-850", "Pure Power 12 850W", "Power Supply", "be quiet!", 0, "80+ Gold / modular", "109.00", "139.00", 2, 2, "F-02"),
    ("CASE-FRA-NORTH", "North ATX", "Case", "Fractal Design", 1, "Mesh / wood front", "119.00", "149.00", 3, 2, "G-01"),
    ("COOL-NOC-NHU12", "NH-U12A", "Cooling", "Noctua", 1, "Dual 120 mm / AM5 + LGA1700", "99.00", "129.00", 6, 2, "H-01"),
]


class Command(BaseCommand):
    help = "Load sample PC parts, a staff login, and a few stock movements."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete existing inventory rows before seeding.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["reset"]:
            StockMovement.objects.all().delete()
            Part.objects.all().delete()
            Category.objects.all().delete()
            Brand.objects.all().delete()
            Supplier.objects.all().delete()

        User = get_user_model()
        user, created = User.objects.get_or_create(
            username="staff",
            defaults={"is_staff": True, "is_superuser": True},
        )
        if created or not user.has_usable_password():
            user.set_password("inventory")
            user.is_staff = True
            user.is_superuser = True
            user.save()

        categories = {}
        for name, description, sort_order in CATEGORIES:
            category, _ = Category.objects.get_or_create(
                name=name,
                defaults={"description": description, "sort_order": sort_order},
            )
            categories[name] = category

        brands = {}
        for name in BRANDS:
            brand, _ = Brand.objects.get_or_create(name=name)
            brands[name] = brand

        suppliers = []
        for name, email, phone in SUPPLIERS:
            supplier, _ = Supplier.objects.get_or_create(
                name=name, defaults={"email": email, "phone": phone}
            )
            suppliers.append(supplier)

        created_parts = 0
        for row in PARTS:
            sku, name, cat, brand, supplier_idx, specs, cost, price, qty, reorder, bin_loc = row
            part, was_created = Part.objects.get_or_create(
                sku=sku,
                defaults={
                    "name": name,
                    "category": categories[cat],
                    "brand": brands[brand],
                    "supplier": suppliers[supplier_idx],
                    "specs": specs,
                    "unit_cost": Decimal(cost),
                    "unit_price": Decimal(price),
                    "quantity": qty,
                    "reorder_level": reorder,
                    "bin_location": bin_loc,
                },
            )
            if was_created:
                created_parts += 1
                if qty:
                    StockMovement.objects.create(
                        part=part,
                        movement_type=StockMovement.MovementType.ADJUST,
                        quantity=qty,
                        quantity_before=0,
                        quantity_after=qty,
                        reason="Opening count",
                        created_by=user,
                    )

        cpu = Part.objects.filter(sku="CPU-AMD-7600").first()
        if cpu and cpu.movements.filter(reason="Counter sale").count() == 0 and cpu.quantity >= 1:
            apply_stock_movement(
                part=cpu,
                movement_type=StockMovement.MovementType.ISSUE,
                quantity=1,
                reason="Counter sale",
                reference="T-1042",
                user=user,
            )

        gpu = Part.objects.filter(sku="GPU-NV-4060").first()
        if gpu and gpu.movements.filter(reason="PO receipt").count() == 0:
            apply_stock_movement(
                part=gpu,
                movement_type=StockMovement.MovementType.RECEIVE,
                quantity=2,
                reason="PO receipt",
                reference="PO-2201",
                user=user,
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded inventory ({created_parts} new parts). "
                "Login: staff / inventory"
            )
        )
