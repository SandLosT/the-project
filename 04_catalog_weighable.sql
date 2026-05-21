-- 04_catalog_weighable.sql — adds weight-based selling to catalog
-- Run in Supabase SQL editor.  After applying: NOTIFY pgrst, 'reload schema';

alter table public.catalog
    add column if not exists sale_unit text not null default 'unit'
        check (sale_unit in ('unit','kg','g')),
    add column if not exists min_fraction_grams integer
        check (min_fraction_grams is null or min_fraction_grams > 0);

-- Semantics of price_cents (documented, not enforced by DB):
--   sale_unit='unit'      → price_cents = price per item
--   sale_unit in (kg,g)   → price_cents = price per 1000 g (per kilogram)
comment on column public.catalog.price_cents is
  'Unit price in cents. For sale_unit in (kg,g) this is the price per kilogram.';
comment on column public.catalog.sale_unit is
  'How the item is sold: unit | kg | g.';
comment on column public.catalog.min_fraction_grams is
  'Minimum sellable mass in grams for weighables (e.g. 100). NULL for unit items.';

-- Integrity: weighables must declare a minimum fraction
alter table public.catalog
    drop constraint if exists catalog_weighable_fraction_chk;
alter table public.catalog
    add  constraint catalog_weighable_fraction_chk
    check (sale_unit = 'unit' or min_fraction_grams is not null);
