# NEXDO — Cloudflare Capacity Audit & Future Migration Strategy

## 1. Current Infrastructure Footprint (Workers Free Plan)

All NEXDO production infrastructure remains strictly on the **Cloudflare Workers Free** plan (`$0/month` additional cost).

| Resource | Current Usage | Cloudflare Free Limit | Utilization | Status |
|---|---:|---:|---:|---|
| Static asset files (`./site`) | ~4,100 files | 20,000 files / version | ~20.5% | OK |
| Worker bundle (`redirects.mjs` + `redirect-map.json`) | ~34 KB | 64 MiB uncompressed | ~0.05% | OK |
| `_redirects` static rules | 0 rules | 2,000 static rules | 0.0% | OK |
| `run_worker_first` patterns | 5 exact `.html` aliases | 100 patterns | 5.0% | OK |
| Static asset requests | Direct edge delivery | 100,000 Worker reqs / day | Minimal Worker invocations | OK |
| Worker CPU per invocation | O(1) JS map lookup (<0.1 ms) | 10 ms / invocation | <1% | OK |
| External subrequests | 0 / invocation | 50 / invocation | 0% | OK |
| KV / D1 storage | 0 B | 1 GB KV / 5 GB D1 | 0% | OK |
| Cron triggers | 0 / 5 | 5 triggers | 0% | OK |

### Why static assets stay off the Worker

`wrangler.jsonc` keeps `assets.run_worker_first` restricted to the five legacy `.html` aliases (`/developer-tools.html`, `/ar/developer-tools.html`, `/ar/security-tools.html`, `/disclosure.html`, `/security-tools.html`).
- Normal pages (`/`, `/about`, `/mobile/`, `/apps/...`) and static assets (`/assets/*.css`, `/assets/*.js`, images, `sitemap.xml`, `robots.txt`, `ads.txt`) exist in `./site` and are served directly by Cloudflare Static Assets at **0 Worker requests**.
- Old migrated URLs were moved to canonical SEO paths during staging, so they do not exist in `./site`. Cloudflare automatically falls through to `worker/redirects.mjs`, which looks up `worker/redirect-map.json` in O(1) and returns HTTP `301` with preserved query parameters.
- Nonexistent URLs fall through to `env.ASSETS.fetch(request)`, which triggers `not_found_handling: "404-page"` and serves `site/404.html` with genuine HTTP `404`.

---

## 2. Automated Capacity Thresholds (70% / 85% / 95%)

`auto_agent/cf_capacity_audit.py` runs during staging and CI audits and enforces three thresholds:

- **70% (`notice`)**: Log early warning and begin preparing next-phase migration.
- **85% (`warning`)**: Emit urgent warning in GitHub Actions summaries and logs.
- **95% (`critical`)**: Fail-closed guard blocks publishing before exceeding Cloudflare Free limits (prevents failed deploys or surprise billing).

Monitored metrics:
1. Static asset file count (`20,000` limit)
2. Worker bundle uncompressed size (`64 MiB` limit)
3. Residual `_redirects` static rules (`2,000` limit)
4. `run_worker_first` pattern count (`100` limit) and wildcard detection (`/*` forbidden)
5. Cron triggers (`5` limit)

---

## 3. Scaling Wall & Future Migration Strategy (Zero Paid Resources)

### The Primary Bottleneck: 20,000 Static Asset Files

At NEXDO's full daily target of **145 items/day** (140 apps/games + 5 blog articles) across **3 locales** (`en`, `fr`, `ar`):
- Daily HTML growth = **435 static HTML files/day**
- Remaining headroom from ~4,100 files = ~15,900 files = **~36.5 days** until the 20,000-file Free limit.
- Notice threshold (70% = 14,000 files) will be reached in **~22–23 days**.

Meanwhile, `worker/redirect-map.json` compresses 6 rules per app (3 locales × 2 slash variants) into 1 entry (~87 bytes/entry), providing **years of headroom** inside the 64 MiB bundle limit.

### Phase 2 Migration Plan (When Static Assets Reach 70% / ~14,000 Files)

Do **not** bundle this database migration with the redirect repair. Execute it cleanly as an isolated phase once redirect stability is proven:

1. **Move App & Blog Content to Cloudflare D1 (Free Tier: 5 GB storage, 5M rows read/day, 100k rows written/day)**
   - Store structured localized app/game/article records (`slug`, `locale`, `category`, `title`, `meta_description`, `summary`, `benefits`, `install`, `limitations`, `official_url`, `logo_url`, `schema_json`, `published_at`) in D1 (`~435 row writes/day` vs `100,000/day` Free limit).
   - Keep `site/assets/*` (CSS, JS, SVG, icons, `ads.txt`, `robots.txt`, `404.html`) as static assets so media and stylesheets continue serving directly from Cloudflare edge without Worker invocations.
2. **Serve Dynamic HTML Shells via Worker + Edge Cache**
   - Keep `run_worker_first` excluding `/assets/*` (e.g., `["/*", "!/assets/*", "!/ads.txt", "!/robots.txt", "!/404.html"]`) only for dynamic routes when transitioning to D1 rendering, OR handle only non-static app detail routes (`/apps/*`, `/fr/apps/*`, `/ar/apps/*`, etc.) via Worker fallthrough so static files never hit the Worker!
   - Even better: because non-static dynamic app routes do not exist in `./site`, Cloudflare automatically invokes the Worker **without** needing `run_worker_first: ["/*"]`, preserving 0 Worker requests for all `/assets/*`, homepages, and category hubs!
   - Cache rendered HTML responses via Cloudflare `caches.default` (Cache API) with `Cache-Control: public, max-age=3600` to keep D1 reads and Worker CPU (<2 ms) minimal.
3. **Partitioned / Streaming Sitemaps**
   - Serve `/sitemap-index.xml` and per-section sitemaps (`/sitemap-pc.xml`, `/sitemap-mobile.xml`, `/sitemap-games.xml`, `/sitemap-blog.xml`) dynamically from D1 so sitemap generation stays fast and bounded under 50,000 URLs per file.
4. **Daily Capacity Cron Monitor**
   - Optionally deploy a lightweight cron check (using 1 of 5 free Worker cron triggers or the existing GitHub Actions `daily-quota-audit.yml` workflow) querying Cloudflare GraphQL Analytics API for daily Worker requests vs `100,000/day` and writing alert state to KV (`1 GB` free).
