"""Raw SQL helpers for inventory reports.

These queries sit beside the Django ORM so the shop can inspect stock with
plain SQL. They use bound parameters and work on SQLite and PostgreSQL.
"""

from django.db import connection


def _fetchall(sql, params=None):
    with connection.cursor() as cursor:
        cursor.execute(sql, params or [])
        columns = [col[0] for col in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]


LOW_STOCK_SQL = """
SELECT
    p.id,
    p.sku,
    p.name,
    c.name AS category,
    b.name AS brand,
    p.quantity,
    p.reorder_level,
    p.bin_location,
    p.unit_cost,
    (p.unit_cost * p.quantity) AS stock_value
FROM inventory_part p
JOIN inventory_category c ON c.id = p.category_id
JOIN inventory_brand b ON b.id = p.brand_id
WHERE p.is_active = %s
  AND p.quantity <= p.reorder_level
ORDER BY p.quantity ASC, p.sku ASC
"""

STOCK_VALUE_BY_CATEGORY_SQL = """
SELECT
    c.name AS category,
    COUNT(p.id) AS part_count,
    COALESCE(SUM(p.quantity), 0) AS units_on_hand,
    COALESCE(SUM(p.unit_cost * p.quantity), 0) AS stock_value
FROM inventory_category c
LEFT JOIN inventory_part p
    ON p.category_id = c.id
   AND p.is_active = %s
GROUP BY c.id, c.name, c.sort_order
ORDER BY c.sort_order, c.name
"""

RECENT_MOVEMENTS_SQL = """
SELECT
    m.id,
    m.created_at,
    m.movement_type,
    m.quantity,
    m.quantity_before,
    m.quantity_after,
    m.reason,
    m.reference,
    p.sku,
    p.name AS part_name
FROM inventory_stockmovement m
JOIN inventory_part p ON p.id = m.part_id
ORDER BY m.created_at DESC
LIMIT %s
"""

DASHBOARD_TOTALS_SQL = """
SELECT
    COUNT(*) AS active_parts,
    COALESCE(SUM(quantity), 0) AS units_on_hand,
    COALESCE(SUM(unit_cost * quantity), 0) AS stock_value,
    COALESCE(SUM(CASE WHEN quantity <= reorder_level THEN 1 ELSE 0 END), 0) AS low_stock_count
FROM inventory_part
WHERE is_active = %s
"""


def low_stock_parts():
    return _fetchall(LOW_STOCK_SQL, [True])


def stock_value_by_category():
    return _fetchall(STOCK_VALUE_BY_CATEGORY_SQL, [True])


def recent_movements(limit=12):
    return _fetchall(RECENT_MOVEMENTS_SQL, [limit])


def dashboard_totals():
    rows = _fetchall(DASHBOARD_TOTALS_SQL, [True])
    return rows[0] if rows else {
        "active_parts": 0,
        "units_on_hand": 0,
        "stock_value": 0,
        "low_stock_count": 0,
    }
