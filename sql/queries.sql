-- Useful inventory queries. Bound parameters are shown as :name.

-- Parts at or below reorder level
SELECT
    p.sku,
    p.name,
    c.name AS category,
    p.quantity,
    p.reorder_level,
    p.bin_location
FROM inventory_part p
JOIN inventory_category c ON c.id = p.category_id
WHERE p.is_active = 1
  AND p.quantity <= p.reorder_level
ORDER BY p.quantity ASC, p.sku ASC;

-- On-hand value by category
SELECT
    c.name AS category,
    COUNT(p.id) AS part_count,
    COALESCE(SUM(p.quantity), 0) AS units_on_hand,
    COALESCE(SUM(p.unit_cost * p.quantity), 0) AS stock_value
FROM inventory_category c
LEFT JOIN inventory_part p
    ON p.category_id = c.id
   AND p.is_active = 1
GROUP BY c.id, c.name, c.sort_order
ORDER BY c.sort_order, c.name;

-- Search parts by SKU, name, or spec
SELECT p.sku, p.name, p.specs, p.quantity, p.unit_price, p.bin_location
FROM inventory_part p
WHERE p.is_active = 1
  AND (
        p.sku LIKE '%' || :q || '%'
     OR p.name LIKE '%' || :q || '%'
     OR p.specs LIKE '%' || :q || '%'
  )
ORDER BY p.name;

-- Ledger for one SKU
SELECT
    m.created_at,
    m.movement_type,
    m.quantity,
    m.quantity_before,
    m.quantity_after,
    m.reason,
    m.reference
FROM inventory_stockmovement m
JOIN inventory_part p ON p.id = m.part_id
WHERE p.sku = :sku
ORDER BY m.created_at DESC;

-- Shop totals
SELECT
    COUNT(*) AS active_parts,
    COALESCE(SUM(quantity), 0) AS units_on_hand,
    COALESCE(SUM(unit_cost * quantity), 0) AS stock_value,
    COALESCE(SUM(CASE WHEN quantity <= reorder_level THEN 1 ELSE 0 END), 0) AS low_stock_count
FROM inventory_part
WHERE is_active = 1;
