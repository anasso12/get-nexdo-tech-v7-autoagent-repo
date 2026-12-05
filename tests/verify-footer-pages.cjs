const { chromium } = require('playwright');
const assert = require('node:assert/strict');

const LEGAL_SLUGS = [
  'about',
  'help',
  'contact',
  'editorial-policy',
  'privacy-policy',
  'terms',
  'cookie-policy',
  'disclosure',
  'copyright',
  'disclaimer',
];

const LOCALES = ['', 'fr/', 'ar/'];
const BASE = process.env.FOOTER_TEST_BASE || 'http://127.0.0.1:8765';

(async () => {
  const browser = await chromium.launch();
  try {
    // 1. Structural, layout, RTL, theme, and anti-card checks across all 30 pages
    for (const width of [320, 768, 1366]) {
      const mobile = width < 961;
      for (const theme of ['light', 'dark']) {
        const ctx = await browser.newContext({
          viewport: { width, height: 900 },
          isMobile: mobile,
          hasTouch: mobile,
          reducedMotion: 'reduce',
        });
        const page = await ctx.newPage();
        await page.addInitScript(t => {
          localStorage.setItem('nexdo-cookie-consent-v1', 'reject');
          localStorage.setItem('nexdo-theme', t);
        }, theme);
        await page.route('**/*', r => {
          const host = new URL(r.request().url()).hostname;
          return host === '127.0.0.1' || host === 'nexdo.tech' ? r.continue() : r.abort();
        });

        // Test all 30 pages at desktop light, and representative/all locales across viewports
        const localesToCheck = (width === 1366 && theme === 'light') ? LOCALES : ['', 'ar/'];
        const slugsToCheck = (width === 1366 && theme === 'light') ? LEGAL_SLUGS : ['about', 'privacy-policy', 'disclosure'];

        for (const loc of localesToCheck) {
          for (const slug of slugsToCheck) {
            const url = `${BASE}/${loc}${slug}.html`;
            await page.goto(url, { waitUntil: 'load' });
            await page.locator('main.nexdo-policy .nexdo-policy-content').waitFor();

            const metrics = await page.evaluate(() => {
              const html = document.documentElement;
              const main = document.querySelector('main');
              const children = [...main.children].filter(el => getComputedStyle(el).display !== 'none');
              const rects = children.map(el => ({
                cls: el.className,
                top: el.getBoundingClientRect().top,
                bottom: el.getBoundingClientRect().bottom,
                left: el.getBoundingClientRect().left,
                right: el.getBoundingClientRect().right,
                width: el.getBoundingClientRect().width,
              }));
              const content = main.querySelector('.nexdo-policy-content');
              const cta = main.querySelector('.nexdo-sponsored-cta');
              const ctaStyle = cta ? getComputedStyle(cta) : null;
              const links = main.querySelector('.nexdo-policy-links');
              const mainRect = main.getBoundingClientRect();
              const csMain = getComputedStyle(main);
              const csContent = getComputedStyle(content);
              const csLinks = getComputedStyle(links);
              const sidebars = [...main.querySelectorAll('aside, [role="complementary"], .sidebar, [class*="sidebar"]')].filter(
                el => getComputedStyle(el).display !== 'none'
              );
              return {
                legalAttr: html.getAttribute('data-legal-page'),
                dir: html.getAttribute('dir'),
                lang: html.getAttribute('lang'),
                theme: html.getAttribute('data-theme'),
                overflowX: html.scrollWidth > html.clientWidth + 1,
                mainDisplay: csMain.display,
                mainFlexDir: csMain.flexDirection,
                mainWidth: mainRect.width,
                contentWidth: content.getBoundingClientRect().width,
                linksWidth: links.getBoundingClientRect().width,
                contentBg: csContent.backgroundColor,
                contentBorderTop: parseFloat(csContent.borderTopWidth),
                contentBorderRadius: parseFloat(csContent.borderTopLeftRadius),
                linksBg: csLinks.backgroundColor,
                linksBorderTop: parseFloat(csLinks.borderTopWidth),
                sidebarsCount: sidebars.length,
                ctaSameColor: Boolean(ctaStyle && ctaStyle.color === ctaStyle.backgroundColor),
                ctaLowContrastBlue: Boolean(ctaStyle && ctaStyle.color === 'rgb(23, 101, 237)' && ctaStyle.backgroundColor === 'rgb(21, 89, 197)'),
                rects,
              };
            });

            assert.equal(metrics.legalAttr, slug, `Missing data-legal-page on ${url}`);
            assert.equal(metrics.ctaSameColor, false, `CTA text matches background on ${url}`);
            assert.equal(metrics.ctaLowContrastBlue, false, `CTA text overridden to blue on blue on ${url}`);
            assert.equal(metrics.theme, theme, `Wrong theme on ${url}`);
            assert.equal(metrics.dir, loc === 'ar/' ? 'rtl' : 'ltr', `Wrong dir on ${url}`);
            assert.equal(metrics.lang, loc === 'ar/' ? 'ar' : loc === 'fr/' ? 'fr' : 'en', `Wrong lang on ${url}`);
            assert.equal(metrics.overflowX, false, `Horizontal overflow at ${width}px on ${url}`);
            assert.equal(metrics.mainDisplay, 'flex', `Expected flex column on ${url}`);
            assert.equal(metrics.mainFlexDir, 'column', `Expected column direction on ${url}`);
            assert.equal(metrics.sidebarsCount, 0, `Visible sidebar found on ${url}`);
            assert.equal(metrics.contentBg, 'rgba(0, 0, 0, 0)', `Card background found on ${url}`);
            assert.equal(metrics.linksBg, 'rgba(0, 0, 0, 0)', `Card background on links on ${url}`);
            assert.equal(metrics.contentBorderTop, 0, `Card border found on ${url}`);
            assert.equal(metrics.linksBorderTop, 0, `Card border on links on ${url}`);
            assert.equal(metrics.contentBorderRadius, 0, `Card radius found on ${url}`);
            assert(Math.abs(metrics.contentWidth - metrics.mainWidth) < 4, `Content not full-width on ${url}: ${metrics.contentWidth} vs ${metrics.mainWidth}`);
            assert(Math.abs(metrics.linksWidth - metrics.mainWidth) < 4, `Links not full-width on ${url}: ${metrics.linksWidth} vs ${metrics.mainWidth}`);

            // Ensure strictly vertical stacking (no two visible children side-by-side)
            for (let i = 1; i < metrics.rects.length; i++) {
              const prev = metrics.rects[i - 1];
              const curr = metrics.rects[i];
              assert(
                curr.top >= prev.bottom - 2,
                `Sections not stacked vertically on ${url} at ${width}px: ${prev.cls} (${prev.bottom}) vs ${curr.cls} (${curr.top})`
              );
            }
          }
        }
        await ctx.close();
      }
    }

    // 2. Ensure application grids and carousels on homepage are untouched
    const ctxHome = await browser.newContext({ viewport: { width: 1366, height: 900 }, reducedMotion: 'reduce' });
    const home = await ctxHome.newPage();
    await home.addInitScript(() => localStorage.setItem('nexdo-cookie-consent-v1', 'reject'));
    await home.route('**/*', r => {
      const host = new URL(r.request().url()).hostname;
      return host === '127.0.0.1' || host === 'nexdo.tech' ? r.continue() : r.abort();
    });
    await home.goto(`${BASE}/`, { waitUntil: 'domcontentloaded' });
    await home.locator('.nexdo-featured-rails').waitFor();
    const homeCheck = await home.evaluate(() => ({
      legalAttr: document.documentElement.getAttribute('data-legal-page'),
      rails: document.querySelectorAll('.nexdo-featured-row').length,
      grids: document.querySelectorAll('.home-category-track').length,
    }));
    assert.equal(homeCheck.legalAttr, null);
    assert(homeCheck.rails >= 3, 'Homepage featured carousels missing');
    assert(homeCheck.grids >= 1, 'Homepage category carousels missing');
    await ctxHome.close();

    console.log('PASS: All 30 localized Footer pages verified (single-column, full-width, no sidebars/cards, RTL, light/dark, responsive 320/768/1366px, carousels preserved).');
  } finally {
    await browser.close();
  }
})().catch(e => {
  console.error(e);
  process.exit(1);
});
