-- PC parts inventory schema
-- Matches the Django models in inventory/models.py.
-- Django migrations are the source of truth for this project;
-- this file is the equivalent SQL for review, teaching, or a manual setup.
-- Dialect: SQLite (Django's default). PostgreSQL notes are inline.

PRAGMA foreign_keys = ON;

CREATE TABLE inventory_category (
    id INTEGER PRIMARY KEY AUTOINCREMENT, -- PostgreSQL: BIGSERIAL PRIMARY KEY
    name VARCHAR(80) NOT NULL UNIQUE,
    slug VARCHAR(90) NOT NULL UNIQUE,
    description TEXT NOT NULL,
    sort_order SMALLINT NOT NULL DEFAULT 0 CHECK (sort_order >= 0)
);

CREATE TABLE inventory_brand (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(80) NOT NULL UNIQUE,
    website VARCHAR(200) NOT NULL
);

CREATE TABLE inventory_supplier (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name VARCHAR(120) NOT NULL UNIQUE,
    email VARCHAR(254) NOT NULL,
    phone VARCHAR(40) NOT NULL,
    notes TEXT NOT NULL
);

CREATE TABLE inventory_part (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku VARCHAR(40) NOT NULL UNIQUE,
    name VARCHAR(160) NOT NULL,
    category_id INTEGER NOT NULL REFERENCES inventory_category (id),
    brand_id INTEGER NOT NULL REFERENCES inventory_brand (id),
    supplier_id INTEGER REFERENCES inventory_supplier (id) ON DELETE SET NULL,
    description TEXT NOT NULL,
    specs VARCHAR(240) NOT NULL,
    unit_cost DECIMAL(10, 2) NOT NULL CHECK (unit_cost >= 0),
    unit_price DECIMAL(10, 2) NOT NULL CHECK (unit_price >= 0),
    quantity INTEGER NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    reorder_level INTEGER NOT NULL DEFAULT 3 CHECK (reorder_level >= 0),
    bin_location VARCHAR(20) NOT NULL,
    is_active BOOL NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NOT NULL
);

CREATE INDEX inventory_part_sku_idx ON inventory_part (sku);
CREATE INDEX inventory_part_qty_reorder_idx ON inventory_part (quantity, reorder_level);
CREATE INDEX inventory_part_active_idx ON inventory_part (is_active);

CREATE TABLE inventory_stockmovement (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    part_id INTEGER NOT NULL REFERENCES inventory_part (id) ON DELETE CASCADE,
    movement_type VARCHAR(3) NOT NULL CHECK (movement_type IN ('IN', 'OUT', 'ADJ')),
    quantity INTEGER NOT NULL CHECK (quantity >= 1),
    quantity_before INTEGER NOT NULL CHECK (quantity_before >= 0),
    quantity_after INTEGER NOT NULL CHECK (quantity_after >= 0),
    reason VARCHAR(200) NOT NULL,
    reference VARCHAR(80) NOT NULL,
    created_by_id INTEGER REFERENCES auth_user (id) ON DELETE SET NULL,
    created_at DATETIME NOT NULL
);

CREATE INDEX inventory_stockmovement_created_idx
    ON inventory_stockmovement (created_at DESC);
