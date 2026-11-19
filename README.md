# GET.NEXDO V7 — Autonomous desktop app publishing system

**Goal**: up to 10 useful, evidence-backed new PC applications daily, spaced over 10 scheduled publishing windows, with 3 localized SEO landing pages and catalog entries for each app.

## Status of this deliverable

- Working Python agent + GitHub Actions schedules + static V6 site.
- **Not connected to the user's Google, GitHub or Cloudflare accounts.** No real Gemini requests or live deployments were performed for this deliverable.
- The website and publishing workflow start operating **only after the owner completes the initial cloud setup**, including a secret Gemini API key.
- Fewer than 10 apps will publish if there are too few reliable candidates or Gemini quota/errors; the workflow refuses to fabricate search-trending claims.
- Automation writes to `site/`, commits generated content, then calls Wrangler to publish `site/` on your **existing Direct Upload Cloudflare Pages project**.
- For Google Trends, a public RSS query can provide trend-topic signals, **not exact app search volumes**. GitHub stars and release recency are separate signals and not proof of a viral app or high Google search demand.

## Required initial configuration (one time)

1. Get a free eligible API key from https://aistudio.google.com/apikey. Make sure the model you select supports Free Tier in your project and check rate limits at https://ai.google.dev/gemini-api/docs/pricing.
2. Create a **private GitHub repo**. Upload the *CONTENTS* of this repository ZIP at the repo root, **including `.github/workflows/auto-publish.yml` and `site/`**.
3. GitHub repo > Settings > Secrets and variables > Actions > **Secrets**:
   - `GEMINI_API_KEY`: Google AI Studio API key (NEVER put this in JS/HTML or public Git)
   - `CLOUDFLARE_ACCOUNT_ID`: from your Cloudflare account
   - `CLOUDFLARE_API_TOKEN`: Cloudflare API token with permissions to deploy to your Pages project; keep least privilege
4. Same GitHub settings > **Variables**:
   - `PAGES_PROJECT`: exact existing Pages project name, e.g. `pc-vault-get` (verify your dashboard; do not assume)
   - `GEMINI_MODEL`: optional, defaults to `gemini-2.5-flash-lite`. Replace only with a model available to your project.
5. Set GitHub Actions workflow permissions to allow committing `contents: write` (the workflow already specifies it).
6. Make sure Cloudflare Pages `get.nexdo.tech` custom domain is attached to the **same project** from `PAGES_PROJECT`.
7. To initialize the existing published site, deploy the separate `get-nexdo-tech-v7-site.zip` manually to your Cloudflare Pages project **once**.
8. GitHub > Actions > `GET.NEXDO — Discover and auto-publish PC apps` > Run workflow > **discover**, then **publish**. Inspect output and your live domain.
9. The schedule runs unattended once those accounts and secrets are connected.

IMPORTANT: Do not configure Git integration and Direct Upload on incompatible project types. This package uses **Wrangler Direct Upload API deployment from GitHub Actions** and does not require Git integration for the existing Pages site. Cloudflare Free Pages currently advertises a build/deploy allocation around 500 per month; 10 daily + occasional manual releases is generally below that, but check current limits and project usage.

## Daily schedule (UTC; Morocco local time changes with DST)

- Discovery: 06:17 UTC
- Publish one new app at 08:11, 09:41, 11:11, 12:41, 14:11, 15:41, 17:11, 18:41, 20:11 and 22:11 UTC.

GitHub scheduled workflows can run **late or be skipped**. Running ten jobs does not guarantee ten publications. Failed or insufficient-evidence entries are not posted automatically. Cloudflare deployment errors are reported in the Actions run, not silently treated as success.

## What the agent verifies

- Uses GitHub public repository search and official GitHub releases, not arbitrary download-aggregator sites.
- Filters for actively updated desktop projects with real installer artifacts, non-fork repositories, at least 350 GitHub stars, known license metadata, at least 90-day repository history and a release in the last 120 days.
- Uses Google Trends public RSS for optional matched topics in several GEOs. This is a **weak topical signal**, not verified high daily search volume.
- Gemini ranks up to ten candidates from supplied evidence. It cannot invent URLs: final repository/release URLs come from the GitHub API.
- Loads an official README and asks Gemini for factual, useful localized English/French/Arabic copy. Rejects thin/incomplete drafts.
- Each app gets `/apps/<slug>/`, `/fr/apps/<slug>/`, `/ar/apps/<slug>/`, app-specific title/description/H1/schema, `hreflang`, Canonical, publisher links, and entry in `sitemap.xml`.
- Adds each new listing to the home directory, its category listing, and `/latest/` / `/fr/latest/` / `/ar/latest/`.
- Publisher links and app files are always free to access; AdBlueMedia Locker remains **optional**, never a requirement or fake conversion claim.
- Does not claim independent hands-on tests, security certification, verified search volume, reviews, or price.

## Where to find new apps

- https://get.nexdo.tech/latest/
- https://get.nexdo.tech/fr/latest/
- https://get.nexdo.tech/ar/latest/

These latest-directory URLs are present in V7 immediately; they show an empty catalog until the first successful publication. The test fixture must never be deployed.

## Test safely

```sh
python -m pip install 'beautifulsoup4>=4.12,<5'
# Use a DISPOSABLE COPY of this directory for fixture test, not the deploy repo
python auto_agent/agent.py --mode test-fixture
python -m http.server 8080 -d site
```

The fixture creates a fictitious app strictly for integration tests. Never push it to the live site.

## Rate limits, SEO and quality

11 Gemini calls/day are estimated (1 ranking + 10 writing calls), **not guaranteed to fit your free API quota**; available quotas vary by account, model and over time. If a Gemini call is quota-limited, publishing fails safely for that run rather than silently using fabricated output.

Google warns against scaled AI content produced just to manipulate rankings. The site should prioritize first-hand testing, licensed screenshots, compatibility checks and corrections to auto-created pages as it grows. Sitemap submission does not guarantee indexing. GitHub project social-preview images are NOT asserted to be genuine application screenshots; replace with authorized real captures for quality and copyright compliance.

## Useful references

- Gemini: https://ai.google.dev/gemini-api/docs/pricing
- GitHub cron schedules: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows
- Cloudflare Wrangler: https://developers.cloudflare.com/workers/wrangler/commands/pages/
- Google quality: https://developers.google.com/search/docs/fundamentals/using-gen-ai-content
