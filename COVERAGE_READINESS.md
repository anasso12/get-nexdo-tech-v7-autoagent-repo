# Search Console remediation — 2026-12-01
Export totals at 2026-11-27: 1264 indexed, 961 not indexed. 31 server errors, 12 404, 28 redirects, 1 noindex, 185 proper canonical alternates, 436 discovered not indexed, 268 crawled not indexed. The uploaded aggregate export contains no URL examples.
- Deploy a real noindex 404 error asset via existing Cloudflare static asset config. Do not redirect nonexistent pages to the homepage.
- Normalize known canonical link aliases during staging; preserve official external links and parameters. Record unresolved links in coverage-internal-links.json, never guess replacements.
- Use coverage-audit workflow for a rotating daily HTTP sample or manual full canonical sitemap scan; inspect CSV. Existing deployment live verification tests actual 404 status. A scan is not a Google indexing report.
- Export individual Search Console issue detail tables for server errors and 404 and supply their URL CSVs. For each live 5xx, inspect Cloudflare logs and verify URL via Google URL Inspection. Restore a missing intended page, redirect only to its real equivalent, otherwise keep true 404.
- Check intentional redirects, noindex and canonical alternates rather than forcing indexing. Keep translated pages with valid canonical/hreflang. Improve useful original content and internal discovery for the 704 discovered/crawled not indexed URLs; Google determines indexation.
- Validate Fix in Search Console only after reproducing and resolving actual issues.
