# GET.NEXDO V6 — App-specific multilingual SEO pages

This version extends the V5 site without removing existing catalog or optional locker behavior.

- 100 applications × 3 languages = **300 new detail pages**.
- Sitemap: **321 indexable URLs** (the 300 new detail pages plus the original 21 indexable catalog, category, and disclosure pages).
- Each app page has descriptive URL, localized canonical, hreflang, unique title/description/H1, full metadata, app preview image and descriptive alt, official external developer links, relevant internal related-app links, and JSON-LD WebPage + SoftwareApplication + BreadcrumbList.
- `SEO_KEYWORD_MAP.csv`: 300 editorial keyword rows. Not measured monthly keyword volumes.
- `SEO_SETUP_V6.md`: deployment checklist and indexability caveats.
- `SEO_AUDIT_REPORT.txt`: static link and metadata QA.

**Important:** Directory-index routing and live Locker behavior require validation on the published domain. Indexing/ranking cannot be guaranteed; descriptions are based on existing catalog data and should be enhanced with first-hand app tests and permitted screenshots.

---

# GET.NEXDO V5 — scalable software library + optional partner locker

Production candidate for https://get.nexdo.tech — static Cloudflare Pages.

## Included
- 100 desktop software listings: 50 previous + 50 new curated apps. All apps have an official publisher/download page.
- EN, FR, AR localized root and 5 category pages each. Arabic RTL supported.
- 4 cards per row desktop, 2 cards mobile. Flip cards retained.
- The **Download free** button triggers the following from a **direct click**:
    1. Opens the dedicated optional AdBlueMedia locker page (`locker.html`) in a *new tab*.
    2. Navigates the original tab to the VERIFIED official direct installer URL where available, otherwise to the publisher's official download page.
- The actual locker embed (provider settings `it=3990548`, `key=e5262`) is loaded ONLY on `locker.html` pages. Calls provider `_CJ()` after the page has loaded. Also offers a manual open button.
- `locker.html` is noindex and makes clear that the partner offer is OPTIONAL and download does not depend on it.

## IMPORTANT LIMITATIONS
1. **Opening new tabs is not guaranteed**: browsers can block popups; allow popups for get.nexdo.tech if needed.
2. **Automatic downloads are not guaranteed** by the browser/publisher; even a direct installer may show a confirmation/redirect. `Content-Disposition` is controlled by the publisher.
3. **Only confirmed direct download routes** are configured for VS Code, Firefox, and 7-Zip Windows x64 (7-Zip pinned to version 26.06 as of 2026-11-14). Other tools navigate to the genuine official publisher page—no guessing. Browser OS detection is advisory; Mac/Linux/ARM32 variants require more testing.
4. 50 *new* listings are editorially selected; **not a verified Top 50 monthly download ranking**. Trends cited include the 2026-11-09 AppsXi chart but most are general curated picks.
5. 100 cards have independent remote *publisher-site screenshots/previews*, not guaranteed official app UI screenshots. They may be missing; local illustrative fallback images from V3 are used. Verify image permissions and self-host approved assets.
6. No conversion verification or reward unlock is implemented. This is an OPTIONAL offer; do NOT present it as required to download software.
7. Third-party `_CJ()` script runs in the partner page and may collect visitor data. Review AdBlueMedia permissions, the script’s security/privacy implications, cookies and consent needs before launching.
8. The `locker.html` page may render only for supported GEO/device traffic and third-party scripts may be blocked. This has not been live tested with an AdBlueMedia-approved session.
9. Test against your account's allowed traffic source/GEO and content policies before public release.

## Test / deploy
- Locally serve the directory (`python -m http.server 8000`) and check each locale and listing.
- Cloudflare Pages Direct Upload: upload all built files as a ZIP; set `get.nexdo.tech` custom domain.
- Check `sitemap.xml`, robots, Search Console. Existing 21 page sitemap still valid, but page content and structured ItemList now reflect 100 listings.
- Confirm paid offer disclosures with AdBlueMedia and validate publisher links periodically.

## Trusted documentation used for direct URLs
- VS Code: https://code.visualstudio.com/docs/supporting/faq
- Mozilla Firefox: https://bugzilla.mozilla.org/show_bug.cgi?id=1896757
- 7-Zip official download link points to official GitHub release: https://7-zip.org/download.html

## V5 update (Nov 2026)
- Hero headlines, CTAs, announcement text, navigation labels and homepage SEO titles/descriptions no longer hardcode the number of apps; adding more listings will not make those labels stale.
- Structured Data keeps actual ItemList entries but removes the manually maintained fixed `numberOfItems` field. Search result count is calculated from the current rendered cards on load.
- Mobile: tap/click **anywhere on the front of a card** to flip it, including the preview image, title and description. Tap blank back area or the × control to return. Download and official links retain their own actions.
- CSS flip reduced from 660ms to 180ms for desktop, **100ms on touch devices**. Tap rather than `touchstart` avoids accidental flips during vertical scrolling.
- Tested in a browser; AdBlueMedia `_CJ()` remains a third-party integration and its live behavior and policies must be tested on the published domain.
