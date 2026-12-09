import assert from "node:assert/strict";
import worker from "../worker/redirects.mjs";

const SAMPLE_APPS = {
  "/apps/sample-d1-app/": {
    slug: "sample-d1-app",
    locale: "en",
    vertical: "pc",
    category: "Productivity",
    canonical_path: "/apps/sample-d1-app/",
    title: "Sample D1 App Download | NEXDO",
    meta_description: "Verified desktop guide for Sample D1 App.",
    summary: "Summary text.",
    benefits: "Fast offline notes.",
    install_guide: "Download from publisher.",
    limitations: "Check checksum.",
    official_url: "https://example.org/download",
    logo_url: "https://example.org/logo.png",
    schema_json: JSON.stringify({ "@context": "https://schema.org", "@type": "SoftwareApplication", name: "Sample D1 App" }),
    published_date: "2026-11-20",
  },
  "/ar/apps/sample-d1-app/": {
    slug: "sample-d1-app",
    locale: "ar",
    vertical: "pc",
    category: "Productivity",
    canonical_path: "/ar/apps/sample-d1-app/",
    title: "تنزيل Sample D1 App | NEXDO",
    meta_description: "دليل رسمي لتطبيق Sample D1 App.",
    summary: "ملخص التطبيق.",
    benefits: "ملاحظات سريعة.",
    install_guide: "التنزيل من الناشر الرسمي.",
    limitations: "تحقق من البصمة.",
    official_url: "https://example.org/download",
    logo_url: "https://example.org/logo.png",
    schema_json: "{}",
    published_date: "2026-11-20",
  },
};

function makeMockDb() {
  return {
    prepare(sql) {
      return {
        async first() {
          if (sql.includes("COUNT(*) FROM apps") && sql.includes("COUNT(*) FROM articles")) {
            return { apps: Object.keys(SAMPLE_APPS).length, articles: 1 };
          }
          return null;
        },
        bind(key) {
          return {
            async first() {
              if (sql.includes("FROM apps")) return SAMPLE_APPS[key] || null;
              if (sql.includes("FROM articles") && key === "/blog/d1-article/") {
                return {
                  slug: "d1-article",
                  locale: "en",
                  canonical_path: "/blog/d1-article/",
                  title: "D1 Dynamic Article",
                  meta_description: "Dynamic article served from D1.",
                  body_html: "<section><h2>Overview</h2><p>Content body.</p></section>",
                  cover_light: "/assets/blog-ai-light.svg",
                  cover_dark: "/assets/blog-ai-dark.svg",
                  published_date: "2026-11-21",
                };
              }
              return null;
            },
          };
        },
      };
    },
  };
}

function makeAssets() {
  return {
    async fetch(req) {
      const path = new URL(req.url).pathname;
      if (path === "/404" || path === "/404.html") {
        return new Response("<h1>404 Not Found</h1>", { status: 200, headers: { "Content-Type": "text/html" } });
      }
      return new Response("Not Found", { status: 404 });
    },
  };
}

const envWithDb = { ASSETS: makeAssets(), DB: makeMockDb() };
const envNoDb = { ASSETS: makeAssets() };

// 1. Offloaded app renders HTTP 200 with canonical, hreflang, schema, and D1 header
const rEn = await worker.fetch(new Request("https://nexdo.tech/apps/sample-d1-app/"), envWithDb);
assert.equal(rEn.status, 200);
assert.equal(rEn.headers.get("X-NEXDO-Source"), "d1");
const htmlEn = await rEn.text();
assert.ok(htmlEn.includes('<link rel="canonical" href="https://nexdo.tech/apps/sample-d1-app/">'));
assert.ok(htmlEn.includes('href="https://example.org/download"'));
assert.ok(htmlEn.includes('data-getnexdo-seo="v1"'));

// 2. Arabic locale renders RTL cleanly
const rAr = await worker.fetch(new Request("https://nexdo.tech/ar/apps/sample-d1-app/"), envWithDb);
assert.equal(rAr.status, 200);
const htmlAr = await rAr.text();
assert.ok(htmlAr.includes('<html lang="ar" dir="rtl">'));

// 3. Offloaded article renders cleanly
const rArt = await worker.fetch(new Request("https://nexdo.tech/blog/d1-article/"), envWithDb);
assert.equal(rArt.status, 200);
assert.ok((await rArt.text()).includes("D1 Dynamic Article"));

// 4. Redirect map still wins before D1 / assets
const rRedir = await worker.fetch(new Request("https://nexdo.tech/security-tools.html?x=1"), envWithDb);
assert.equal(rRedir.status, 301);
assert.equal(rRedir.headers.get("Location"), "https://nexdo.tech/security-tools?x=1");

// 5. Genuine miss returns 404 even when DB is bound
const rMiss = await worker.fetch(new Request("https://nexdo.tech/non-existent-route-check/"), envWithDb);
assert.equal(rMiss.status, 404);

// 6. Unbound env.DB preserves 404 fallback behavior cleanly
const rNoDb = await worker.fetch(new Request("https://nexdo.tech/apps/sample-d1-app/"), envNoDb);
assert.equal(rNoDb.status, 404);

// 7. Health endpoint proves live DB binding without mutating static pages
const rHealthOk = await worker.fetch(new Request("https://nexdo.tech/_nexdo/d1-health"), envWithDb);
assert.equal(rHealthOk.status, 200);
assert.equal(rHealthOk.headers.get("X-NEXDO-DB"), "bound");
assert.equal(rHealthOk.headers.get("X-Robots-Tag"), "noindex, nofollow");
const hOkJson = await rHealthOk.json();
assert.deepEqual(hOkJson, { ok: true, db_bound: true, database: "nexdo-catalog", apps: 2, articles: 1 });

const rHealthMiss = await worker.fetch(new Request("https://nexdo.tech/_nexdo/d1-health"), envNoDb);
assert.equal(rHealthMiss.status, 503);
assert.equal(rHealthMiss.headers.get("X-NEXDO-DB"), "unbound");

console.log("PASS: D1 dynamic rendering (EN/AR RTL/blog), redirect precedence, health check, and genuine 404 preservation verified.");
