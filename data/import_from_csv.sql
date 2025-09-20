
-- =====================================================================
-- EuroMart CSV → PostgreSQL importer
-- Usage (psql):
--   psql "$DATABASE_URL" -v CSV_PATH='/absolute/path/germany_to_georgia_top200_products.csv' -f import_from_csv.sql
--
-- The CSV must have a header row. The following columns (case-insensitive)
-- are recognized; any missing columns will be treated as NULL:
--   title, brand, category, sku, slug, de_price_eur, ge_target_price_eur,
--   currency, short_description, long_description, source_url, image_url
--
-- The script is idempotent and enforces uniqueness for:
--   brands.name, brands.slug, categories.slug, products.sku, products.slug
-- =====================================================================

BEGIN;

-- Safety: enable required extensions (no-op if already present)
CREATE EXTENSION IF NOT EXISTS citext;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- -----------------------
-- Helper: slugify(text)
-- -----------------------
CREATE OR REPLACE FUNCTION slugify(txt text)
RETURNS text LANGUAGE sql IMMUTABLE AS $$
  SELECT NULLIF(
    regexp_replace(lower(unaccent(coalesce(txt,''))), '[^a-z0-9]+', '-', 'g')
  , '-');
$$;

-- If unaccent isn't installed, fall back (ignore errors)
DO $$ BEGIN
  PERFORM 1 FROM pg_extension WHERE extname='unaccent';
  IF NOT FOUND THEN
    -- Try to create; if unavailable, ignore
    BEGIN
      CREATE EXTENSION unaccent;
    EXCEPTION WHEN undefined_file THEN
      -- keep slugify working without unaccent
      NULL;
    END;
  END IF;
END $$;

-- -----------------------------------------------
-- Helper: find or create unique value with suffix
--   next_unique('table','col','base')
-- -----------------------------------------------
CREATE OR REPLACE FUNCTION next_unique(tbl regclass, col name, base text)
RETURNS text
LANGUAGE plpgsql VOLATILE AS $$
DECLARE
  candidate text := base;
  i int := 1;
  q text;
  exists bool;
BEGIN
  IF candidate IS NULL OR candidate = '' THEN
    candidate := 'item-' || left(md5(random()::text), 8);
  END IF;

  LOOP
    q := format('SELECT EXISTS (SELECT 1 FROM %s WHERE %I = $1)', tbl, col);
    EXECUTE q INTO exists USING candidate;
    EXIT WHEN NOT exists;
    i := i + 1;
    candidate := base || '-' || i::text;
  END LOOP;
  RETURN candidate;
END $$;

-- ----------------------------
-- 1) Staging table (TEMP)
-- ----------------------------
DROP TABLE IF EXISTS staging_products;
CREATE TEMP TABLE staging_products (
  raw_title                text,
  raw_brand                text,
  raw_category             text,
  raw_sku                  text,
  raw_slug                 text,
  raw_de_price_eur         text,
  raw_ge_target_price_eur  text,
  raw_currency             text,
  raw_short_description    text,
  raw_long_description     text,
  raw_source_url           text,
  raw_image_url            text
);

-- Import CSV → staging (server-side COPY expects absolute path)
-- Pass the file via psql variable: -v CSV_PATH='/abs/path/file.csv'
\copy staging_products FROM :'CSV_PATH' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');

-- -----------------------------------------
-- 2) Normalize staging → clean_staging CTE
-- -----------------------------------------
WITH cleaned AS (
  SELECT
    nullif(trim(raw_title), '')                              AS title,
    nullif(trim(raw_brand), '')                              AS brand,
    nullif(trim(raw_category), '')                           AS category,
    nullif(trim(raw_sku), '')                                AS sku0,
    nullif(trim(raw_slug), '')                               AS slug0,
    NULLIF(regexp_replace(coalesce(raw_de_price_eur,''), '[^0-9\.\,]', '', 'g'), '')::numeric(10,2) AS de_price_eur,
    NULLIF(regexp_replace(coalesce(raw_ge_target_price_eur,''), '[^0-9\.\,]', '', 'g'), '')::numeric(10,2) AS ge_target_price_eur,
    COALESCE(NULLIF(trim(raw_currency), ''), 'EUR')          AS currency,
    NULLIF(trim(raw_short_description), '')                  AS short_description,
    NULLIF(trim(raw_long_description), '')                   AS long_description,
    NULLIF(trim(raw_source_url), '')                         AS source_url,
    NULLIF(trim(raw_image_url), '')                          AS image_url,

    -- derived slugs
    slugify(nullif(trim(raw_brand), ''))                     AS brand_slug0,
    slugify(nullif(trim(raw_category), ''))                  AS category_slug0,
    slugify(nullif(trim(raw_title), ''))                     AS title_slug
  FROM staging_products
),
-- 3) Upsert brands
ins_brands AS (
  INSERT INTO brands (slug, name)
  SELECT DISTINCT
    COALESCE(brand_slug0, slugify(brand)) AS slug,
    brand::citext                        AS name
  FROM cleaned
  WHERE brand IS NOT NULL
  ON CONFLICT (name) DO UPDATE
    SET slug = COALESCE(EXCLUDED.slug, brands.slug)
  RETURNING id, name::text, slug
),
-- 4) Upsert categories (flat)
ins_categories AS (
  INSERT INTO categories (slug, name)
  SELECT DISTINCT
    COALESCE(category_slug0, slugify(category)) AS slug,
    category::citext                            AS name
  FROM cleaned
  WHERE category IS NOT NULL
  ON CONFLICT (slug) DO NOTHING
  RETURNING id, name::text, slug
),
-- Preload brand/category maps
brand_map AS (
  SELECT b.id, b.slug FROM brands b
),
cat_map AS (
  SELECT c.id, c.slug FROM categories c
),
-- 5) Prepare products rows with guaranteed unique sku/slug
prep_products AS (
  SELECT
    c.title,
    -- resolve brand/category ids by slug
    bm.id AS brand_id,
    cm.id AS category_id,
    COALESCE(c.de_price_eur, NULL)         AS de_price_eur,
    COALESCE(c.ge_target_price_eur, NULL)  AS ge_target_price_eur,
    NULLIF(round(100*(
      CASE
        WHEN c.de_price_eur > 0 AND c.ge_target_price_eur IS NOT NULL
          THEN (c.ge_target_price_eur - c.de_price_eur) / c.de_price_eur
        ELSE NULL
      END
    )::numeric,2),0)::numeric(5,2)         AS target_margin_pct,
    COALESCE(c.currency, 'EUR')            AS currency,
    c.short_description,
    c.long_description,
    c.source_url,
    TRUE                                   AS is_active,

    -- initial sku/slug (may be NULL)
    c.sku0                                 AS sku0,
    COALESCE(c.slug0, c.title_slug)        AS slug0,

    -- recomputed slugs for lookup
    COALESCE(c.brand_slug0, slugify(c.brand))     AS brand_slug,
    COALESCE(c.category_slug0, slugify(c.category)) AS category_slug,

    -- pass image
    c.image_url
  FROM cleaned c
  LEFT JOIN brand_map bm ON bm.slug = COALESCE(c.brand_slug0, slugify(c.brand))
  LEFT JOIN cat_map   cm ON cm.slug = COALESCE(c.category_slug0, slugify(c.category))
),
-- 6) Insert products one-by-one ensuring unique sku & slug
ins_products AS (
  SELECT
    p.*,
    -- compute unique sku/slug using helpers against live table
    next_unique('products', 'sku',  COALESCE(NULLIF(p.sku0,''), 'sku-' || p.slug0)) AS final_sku,
    next_unique('products', 'slug', p.slug0)                                        AS final_slug
  FROM prep_products p
),
do_insert AS (
  INSERT INTO products
    (sku, slug, title, brand_id, category_id,
     de_price_eur, ge_target_price_eur, target_margin_pct,
     currency, short_description, long_description, source_url, is_active)
  SELECT
    final_sku, final_slug, title, brand_id, category_id,
    de_price_eur, ge_target_price_eur, target_margin_pct,
    currency, short_description, long_description, source_url, is_active
  FROM ins_products
  ON CONFLICT (sku) DO NOTHING
  RETURNING id, slug
),
-- Map image urls → product_images (primary)
ins_images AS (
  INSERT INTO product_images (product_id, url, is_primary, sort_order)
  SELECT p.id, i.image_url, TRUE, 0
  FROM ins_products i
  JOIN products p ON p.slug = i.final_slug
  WHERE i.image_url IS NOT NULL
  ON CONFLICT DO NOTHING
  RETURNING product_id
)
SELECT
  (SELECT count(*) FROM ins_brands)     AS brands_upserted,
  (SELECT count(*) FROM ins_categories) AS categories_upserted,
  (SELECT count(*) FROM do_insert)      AS products_inserted,
  (SELECT count(*) FROM ins_images)     AS images_added;

COMMIT;

-- =========================
-- Post-run quick sanity:
-- SELECT * FROM v_products_public LIMIT 50;
-- =========================
