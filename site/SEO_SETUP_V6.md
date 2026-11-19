# GET.NEXDO V6 — App SEO deployment notes

## Built
- 100 unique application URLs in English, French and Arabic = **300 statically rendered app pages**.
- 21 previous directory/category/disclosure pages retained. Total: **321 sitemap entries** (excluding the noindex locker pages).
- Canonical self-links per locale, en/fr/ar/x-default hreflang on every app page (also listed in XML sitemap), English-first app slugs.
- App-specific titles, descriptions, H1, preview image + alt, publisher link, useful body copy and internal related-app links.
- JSON-LD `SoftwareApplication`, `WebPage` and `BreadcrumbList`. No fabricated price, reviews, ratings or version data.
- Updated index/category `ItemList` URLs to the individual pages; explicit visible links from the cards to their app pages.
- Real app information is taken from V5 existing summaries. For images: the site already uses externally hosted previews; check legal rights and availability, replace as necessary.
- `SEO_KEYWORD_MAP.csv` contains a suggested primary and secondary keyword per app per locale. These are **editorial intent hypotheses**, not measured keyword volumes or rankings.

## Page routes
`/apps/obs-studio/`, `/fr/apps/obs-studio/`, `/ar/apps/obs-studio/` with disk file `apps/obs-studio/index.html`.

## Before publishing
1. Upload **all** ZIP files to your Cloudflare Pages project at `get.nexdo.tech` (replace previous deploy; do not cherry-pick only `apps/`).
2. Open `/apps/obs-studio/` and 2 other app pages on production, check canonical status code 200, CSS, language switches, and publisher links.
3. Confirm a Cloudflare Pages directory index works with your deployment mode; if it does not, configure clean URL rewrite or use explicit `/apps/obs-studio/index.html` in code/canonicals consistently.
4. Verify remote preview licenses/quality; external images are not guaranteed to load. Fallback previews are illustrative only.
5. Submit `https://get.nexdo.tech/sitemap.xml` in Google Search Console. URL Inspection for sample EN/FR/AR app pages; inspect generated structured data with Google Rich Results Test.
6. Add substantive original, app-specific testing evidence, screenshots with permissions, tested operating systems, limitations and comparisons over time to improve search usefulness and differentiation. Avoid publishing hundreds of thin near-identical pages solely to rank.
7. Review consent and traffic rules for the optional AdBlueMedia Locker before launch. Do not require offers for free publisher downloads.
8. Monitor Search Console impressions and queries for 4–8 weeks; choose keyword refinements from measured data. Rankings and indexing cannot be guaranteed.

## Technical notes
- Direct-download behavior is inherited; downloader JS updated to always use absolute `/locker.html` (and `/fr/locker.html`, `/ar/locker.html`) so nested app routes work.
- The optional Locker remains on its own page, not embedded into individual app pages. These pages are indexable and accessible without user actions, JavaScript or conversion events.
- Robots.txt includes the sitemap and leaves pages crawlable. Existing locker pages are noindex and omitted.
- No `<meta keywords>` tag because Google ignores it; stuffing keyword variants is counterproductive.
- No made-up star ratings or fake user reviews; `SoftwareApplication` rich results are not guaranteed without eligible data.
