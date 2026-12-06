-- Phase 2 Cloudflare D1 schema for NEXDO catalog scaling past 20,000 static assets
-- Free tier: 5 GB storage, 5M row reads/day, 100k row writes/day ($0/month)

CREATE TABLE IF NOT EXISTS apps (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  slug TEXT NOT NULL,
  locale TEXT NOT NULL CHECK (locale IN ('en', 'fr', 'ar')),
  vertical TEXT NOT NULL,
  category TEXT NOT NULL,
  canonical_path TEXT NOT NULL UNIQUE,
  title TEXT NOT NULL,
  meta_description TEXT NOT NULL,
  summary TEXT NOT NULL DEFAULT '',
  benefits TEXT NOT NULL DEFAULT '',
  install_guide TEXT NOT NULL DEFAULT '',
  limitations TEXT NOT NULL DEFAULT '',
  official_url TEXT NOT NULL,
  logo_url TEXT NOT NULL DEFAULT '',
  schema_json TEXT NOT NULL DEFAULT '{}',
  published_date TEXT NOT NULL,
  updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_apps_locale_vertical_date
  ON apps (locale, vertical, published_date DESC);

CREATE INDEX IF NOT EXISTS idx_apps_category_locale
  ON apps (category, locale, published_date DESC);

CREATE TABLE IF NOT EXISTS articles (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  slug TEXT NOT NULL,
  locale TEXT NOT NULL CHECK (locale IN ('en', 'fr', 'ar')),
  canonical_path TEXT NOT NULL UNIQUE,
  title TEXT NOT NULL,
  meta_description TEXT NOT NULL,
  body_html TEXT NOT NULL,
  cover_light TEXT NOT NULL DEFAULT '',
  cover_dark TEXT NOT NULL DEFAULT '',
  published_date TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_articles_locale_date
  ON articles (locale, published_date DESC);
