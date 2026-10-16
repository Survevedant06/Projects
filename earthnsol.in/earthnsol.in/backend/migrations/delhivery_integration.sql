-- ============================================================
-- EarthNsol — Delhivery Shipping Integration Migration
-- Run this once in Supabase → SQL Editor.
-- Safe to re-run: every statement uses IF NOT EXISTS.
-- ============================================================

-- 1. Product shipping attributes -------------------------------------------
ALTER TABLE products
  ADD COLUMN IF NOT EXISTS sku        TEXT,
  ADD COLUMN IF NOT EXISTS weight_kg  NUMERIC(10,3),
  ADD COLUMN IF NOT EXISTS length_cm  NUMERIC(10,2),
  ADD COLUMN IF NOT EXISTS width_cm   NUMERIC(10,2),
  ADD COLUMN IF NOT EXISTS height_cm  NUMERIC(10,2);

CREATE UNIQUE INDEX IF NOT EXISTS products_sku_unique_idx
  ON products (sku) WHERE sku IS NOT NULL AND sku <> '';

-- 2. Order shipping / structured address + Delhivery shipment fields ------
-- (full_name, phone, address, state, pin_code, weight_kg already exist)
ALTER TABLE orders
  ADD COLUMN IF NOT EXISTS city                  TEXT,
  ADD COLUMN IF NOT EXISTS country                TEXT DEFAULT 'India',
  ADD COLUMN IF NOT EXISTS package_length_cm      NUMERIC(10,2),
  ADD COLUMN IF NOT EXISTS package_width_cm       NUMERIC(10,2),
  ADD COLUMN IF NOT EXISTS package_height_cm      NUMERIC(10,2),
  ADD COLUMN IF NOT EXISTS shipment_status        TEXT,        -- e.g. created / in_transit / delivered / cancelled / failed
  ADD COLUMN IF NOT EXISTS awb_number              TEXT,        -- Delhivery waybill number
  ADD COLUMN IF NOT EXISTS delhivery_shipment_id  TEXT,
  ADD COLUMN IF NOT EXISTS shipping_label_url     TEXT,
  ADD COLUMN IF NOT EXISTS pickup_location        TEXT,
  ADD COLUMN IF NOT EXISTS shipment_api_response  JSONB,
  ADD COLUMN IF NOT EXISTS shipment_created_at    TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS shipment_last_tracked_at TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS shipment_latest_event   TEXT;

CREATE INDEX IF NOT EXISTS orders_awb_number_idx ON orders (awb_number);

-- 3. API call audit log — every Delhivery request/response is written here,
--    so shipment problems can be diagnosed after the fact.
CREATE TABLE IF NOT EXISTS delivery_logs (
  id               BIGSERIAL PRIMARY KEY,
  order_id         UUID REFERENCES orders(id) ON DELETE SET NULL,
  action           TEXT NOT NULL,       -- createShipment / cancelShipment / trackShipment / etc.
  request_payload  JSONB,
  response_payload JSONB,
  success          BOOLEAN NOT NULL DEFAULT false,
  http_status      INTEGER,
  created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS delivery_logs_order_id_idx ON delivery_logs (order_id);
CREATE INDEX IF NOT EXISTS delivery_logs_created_at_idx ON delivery_logs (created_at DESC);

-- RLS: backend only ever talks to this table via the service_role key
-- (which bypasses RLS), so this just blocks any accidental client-side access.
ALTER TABLE delivery_logs ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Admins can view delivery logs"
  ON delivery_logs FOR SELECT TO authenticated
  USING (auth.uid() IN (SELECT id FROM users WHERE email IN (SELECT email FROM admins)));
