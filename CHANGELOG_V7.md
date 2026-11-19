# V7 — Autonomous publisher

- Keeps V6 static catalog and existing AdBlueMedia optional locker unchanged.
- Adds `/latest/`, `/fr/latest/`, `/ar/latest/` and navigational links to them.
- Adds daily discovery pipeline: public Google Trends RSS + GitHub repository/releases evidence.
- Adds Gemini rank + three-language SEO writing, with guardrails against invented search volumes or product specs.
- Adds ten staggered UTC publishing schedule slots in GitHub Actions.
- Generates three detail pages, updates category/home cards, creates links and updates XML sitemap for every verified new app.
- Adds a pre-deploy SEO quality gate and a durable queue/history in `auto_agent/state/`.
- Deploys to your existing Cloudflare Pages project using Wrangler when secrets and project configuration are provided.
- No live API calls, account connection or publication are included in this offline artifact.

**Source distinction:** Google Trends RSS provides occasional search-topic references, GitHub provides repository popularity/release recency; neither can prove the 10 most-searched PC apps on a given day.
