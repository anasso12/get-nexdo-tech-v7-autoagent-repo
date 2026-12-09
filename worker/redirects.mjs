// worker/redirects.mjs
//
// Scalable redirect layer for nexdo.tech.
//
// Replaces the `_redirects` static-rule approach, which is hard-capped by
// Cloudflare at 2,000 static rules (Workers Free AND Paid — see
// https://developers.cloudflare.com/workers/platform/limits/#static-assets).
//
// Design:
//   * redirect-map.json is generated at build time by auto_agent/public_urls.py
//   * keys are LOCALE-AGNOSTIC and TRAILING-SLASH-NORMALIZED, which collapses
//     6 rules per migrated app (3 locales x 2 slash variants) down to 1 entry
//   * lookups are O(1) — far inside the 10 ms Free-plan CPU budget
//   * query strings are always preserved
//   * every redirect response is a genuine HTTP 301
//   * chains and loops are collapsed/rejected at build time, and guarded again
//     at runtime
//   * static assets and current pages are served directly by Cloudflare Static
//     Assets without invoking the Worker (run_worker_first is restricted to
//     the 5 legacy .html aliases); not_found_handling: "none" ensures
//     unmatched legacy paths invoke the Worker for O(1) 301 redirects instead
//     of returning an edge 404 before redirects run; genuine misses fall
//     through to env.ASSETS.fetch() and render /404.html with HTTP 404

import redirectMap from "./redirect-map.json" with { type: "json" };

const CANONICAL_HOST = "nexdo.tech";
const LEGACY_HOSTS = new Set(["get.nexdo.tech", "www.nexdo.tech"]);
const LOCALES = new Set(["ar", "fr"]);

/** Strip a trailing slash, preserving "/" itself. */
function normalizePath(pathname) {
  if (pathname.length > 1 && pathname.endsWith("/")) return pathname.slice(0, -1);
  return pathname;
}

/** Split "/ar/games/apps/x" -> { locale: "ar", rest: "/games/apps/x" }. */
function splitLocale(pathname) {
  const slash = pathname.indexOf("/", 1);
  if (slash === -1) return { locale: "", rest: pathname };
  const first = pathname.slice(1, slash);
  if (!LOCALES.has(first)) return { locale: "", rest: pathname };
  return { locale: first, rest: pathname.slice(slash) };
}

function resolveDestination(pathname) {
  const path = normalizePath(pathname);
  const { locale, rest } = splitLocale(path);
  const target = Object.prototype.hasOwnProperty.call(redirectMap, rest)
    ? redirectMap[rest]
    : undefined;

  if (target === undefined) return null;

  const destination = locale ? `/${locale}${target}` : target;
  // Runtime loop guard: never redirect a path onto itself.
  if (normalizePath(destination) === path) return null;
  return destination;
}

function redirect(location, search) {
  return new Response(null, {
    status: 301,
    headers: {
      Location: `https://${CANONICAL_HOST}${location}${search}`,
      "Cache-Control": "public, max-age=3600",
    },
  });
}

function escHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function renderD1AppHtml(row) {
  const lang = LOCALES.has(row.locale) ? row.locale : "en";
  const dirAttr = lang === "ar" ? ' dir="rtl"' : "";
  const prefix = lang === "en" ? "" : `/${lang}`;
  const canonUrl = `https://${CANONICAL_HOST}${row.canonical_path}`;
  const basePath = row.canonical_path.replace(/^\/(fr|ar)(?=\/)/, "");
  const btnText = lang === "fr" ? "Site officiel / Télécharger" : lang === "ar" ? "الموقع الرسمي / التنزيل" : "Official Website & Download";
  const hHighlights = lang === "fr" ? "Pourquoi l'utiliser" : lang === "ar" ? "أبرز المزايا" : "Highlights";
  const hInstall = lang === "fr" ? "Comment l'obtenir" : lang === "ar" ? "طريقة الحصول والتثبيت" : "How to Get & Install";
  const hNotes = lang === "fr" ? "Limites et compatibilité" : lang === "ar" ? "ملاحظات والتوافق" : "Notes & Limitations";
  const cleanTitle = row.title.replace(/\s*\|\s*NEXDO\s*$/, "");
  const dateBadge = row.published_date ? `<time datetime="${escHtml(row.published_date)}">${escHtml(row.published_date)}</time>` : "";
  return `<!doctype html>
<html lang="${lang}"${dirAttr}>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="google-adsense-account" content="ca-pub-8374518061453683">
  <script data-nexdo-first-paint="1">try{var t=localStorage.getItem('nexdo-theme');t=t==='system'?(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'):t==='dark'?'dark':'light';document.documentElement.dataset.theme=t;document.documentElement.style.colorScheme=t}catch(e){}</script>
  <title>${escHtml(row.title)}</title>
  <meta name="description" content="${escHtml(row.meta_description)}">
  <meta name="robots" content="index,follow">
  <meta property="og:type" content="website">
  <meta property="og:title" content="${escHtml(row.title)}">
  <meta property="og:description" content="${escHtml(row.meta_description)}">
  <meta property="og:url" content="${escHtml(canonUrl)}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="${escHtml(row.title)}">
  <meta name="twitter:description" content="${escHtml(row.meta_description)}">
  <link rel="canonical" href="${escHtml(canonUrl)}">
  <link rel="alternate" hreflang="en" href="https://${CANONICAL_HOST}${escHtml(basePath)}">
  <link rel="alternate" hreflang="fr" href="https://${CANONICAL_HOST}/fr${escHtml(basePath)}">
  <link rel="alternate" hreflang="ar" href="https://${CANONICAL_HOST}/ar${escHtml(basePath)}">
  <link rel="alternate" hreflang="x-default" href="https://${CANONICAL_HOST}${escHtml(basePath)}">
  <link rel="stylesheet" href="/assets/nexdo-design-system.css" data-nexdo-design="1">
  <link rel="stylesheet" href="/assets/nexdo-flat-glass.css">
  <link rel="stylesheet" href="/assets/brand-flip-cards.css">
  <link rel="stylesheet" href="/assets/detail-artwork.css">
  <link rel="stylesheet" href="/assets/site-detail.css">
  <link rel="stylesheet" href="/assets/platform-downloads.css">
  <link rel="stylesheet" href="/assets/page-quality.css">
  <script type="text/plain" data-nexdo-consent-tag="1" async src="https://www.googletagmanager.com/gtm.js?id=GTM-WLFJN7N3"></script>
  <script type="text/plain" data-nexdo-consent-tag="1" async src="https://www.googletagmanager.com/gtm.js?id=GTM-W49R76XL"></script>
  <script type="application/ld+json" data-getnexdo-seo="v1">${String(row.schema_json || "{}").replace(/<\//g, "<\\/")}</script>
</head>
<body>
  <header class="header"><div class="wrap"><nav class="nav"><a class="brand" href="${prefix}/"><span class="brand-word"><span class="brand-hot">NEXDO</span><small>.TECH</small></span></a><div class="nav-links"><a href="${prefix}/mobile/">Mobile</a><a href="${prefix}/games/">Games</a><a href="${prefix}/latest/">Latest</a><a href="${prefix}/blog/">Blog</a></div></nav></div></header>
  <main id="main" class="wrap nexdo-detail-layout">
    <section class="detail-hero">
      <div class="detail-media nexdo-app-detail-art">${row.logo_url ? `<img src="${escHtml(row.logo_url)}" alt="${escHtml(cleanTitle)}" loading="eager" decoding="async">` : ""}</div>
      <div class="detail-meta">
        <span class="badge">${escHtml(row.category)}</span> ${dateBadge}
        <h1>${escHtml(cleanTitle)}</h1>
        <p>${escHtml(row.summary)}</p>
        <div class="detail-buttons"><a class="back-link" href="${escHtml(row.official_url)}" target="_blank" rel="noopener noreferrer">${escHtml(btnText)}</a></div>
      </div>
    </section>
    <article class="detail-copy">
      ${row.benefits ? `<section><h2>${escHtml(hHighlights)}</h2><p>${escHtml(row.benefits)}</p></section>` : ""}
      ${row.install_guide ? `<section><h2>${escHtml(hInstall)}</h2><p>${escHtml(row.install_guide)}</p></section>` : ""}
      ${row.limitations ? `<section><h2>${escHtml(hNotes)}</h2><p>${escHtml(row.limitations)}</p></section>` : ""}
    </article>
  </main>
  <footer class="footer nexdo-pro-footer"><div class="wrap"><a href="${prefix}/about">About</a> · <a href="${prefix}/help">Help</a> · <a href="${prefix}/contact">Contact</a> · <a href="${prefix}/privacy-policy">Privacy</a> · <a href="${prefix}/terms">Terms</a> · <a href="${prefix}/disclosure">Disclosure</a></div></footer>
  <script src="/assets/nexdo-experience.js" defer></script>
  <script src="/assets/mobile-nav.js" defer></script>
  <script src="/assets/download-gate.js" defer></script>
  <script src="/assets/consent.js" defer></script>
</body>
</html>`;
}

function renderD1ArticleHtml(row) {
  const lang = LOCALES.has(row.locale) ? row.locale : "en";
  const dirAttr = lang === "ar" ? ' dir="rtl"' : "";
  const prefix = lang === "en" ? "" : `/${lang}`;
  const canonUrl = `https://${CANONICAL_HOST}${row.canonical_path}`;
  const basePath = row.canonical_path.replace(/^\/(fr|ar)(?=\/)/, "");
  const backLabel = lang === "fr" ? "Retour au blog" : lang === "ar" ? "العودة للمدونة" : "Back to blog";
  return `<!doctype html>
<html lang="${lang}"${dirAttr}>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="google-adsense-account" content="ca-pub-8374518061453683">
  <script data-nexdo-first-paint="1">try{var t=localStorage.getItem('nexdo-theme');t=t==='system'?(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'):t==='dark'?'dark':'light';document.documentElement.dataset.theme=t;document.documentElement.style.colorScheme=t}catch(e){}</script>
  <title>${escHtml(row.title)} | NEXDO</title>
  <meta name="description" content="${escHtml(row.meta_description)}">
  <meta name="robots" content="index,follow">
  <meta property="og:type" content="article">
  <meta property="og:title" content="${escHtml(row.title)}">
  <meta property="og:description" content="${escHtml(row.meta_description)}">
  <meta property="og:url" content="${escHtml(canonUrl)}">
  <meta property="og:image" content="https://${CANONICAL_HOST}${escHtml(row.cover_light || "/assets/blog-ai-light.svg")}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="${escHtml(row.title)}">
  <meta name="twitter:description" content="${escHtml(row.meta_description)}">
  <link rel="canonical" href="${escHtml(canonUrl)}">
  <link rel="alternate" hreflang="en" href="https://${CANONICAL_HOST}${escHtml(basePath)}">
  <link rel="alternate" hreflang="fr" href="https://${CANONICAL_HOST}/fr${escHtml(basePath)}">
  <link rel="alternate" hreflang="ar" href="https://${CANONICAL_HOST}/ar${escHtml(basePath)}">
  <link rel="alternate" hreflang="x-default" href="https://${CANONICAL_HOST}${escHtml(basePath)}">
  <link rel="stylesheet" href="/assets/nexdo-design-system.css" data-nexdo-design="1">
  <link rel="stylesheet" href="/assets/nexdo-flat-glass.css">
  <link rel="stylesheet" href="/assets/page-quality.css">
  <script type="text/plain" data-nexdo-consent-tag="1" async src="https://www.googletagmanager.com/gtm.js?id=GTM-WLFJN7N3"></script>
  <script type="text/plain" data-nexdo-consent-tag="1" async src="https://www.googletagmanager.com/gtm.js?id=GTM-W49R76XL"></script>
</head>
<body>
  <header class="header"><div class="wrap"><nav class="nav"><a class="brand" href="${prefix}/"><span class="brand-word"><span class="brand-hot">NEXDO</span><small>.TECH</small></span></a><div class="nav-links"><a href="${prefix}/mobile/">Mobile</a><a href="${prefix}/games/">Games</a><a href="${prefix}/latest/">Latest</a><a href="${prefix}/blog/">Blog</a></div></nav></div></header>
  <main id="main" class="wrap nexdo-blog blog-article-page"><a href="${prefix}/blog/">← ${escHtml(backLabel)}</a><article><h1>${escHtml(row.title)}</h1><p class="blog-meta">NEXDO · ${escHtml(row.published_date)}</p>${row.cover_light ? `<figure><span class="blog-art"><img class="blog-art-dark" src="${escHtml(row.cover_dark || row.cover_light)}" width="1200" height="630" alt="${escHtml(row.title)}"><img class="blog-art-light" src="${escHtml(row.cover_light)}" width="1200" height="630" alt="${escHtml(row.title)}"></span></figure>` : ""}${row.body_html || ""}</article></main>
  <footer class="footer nexdo-pro-footer"><div class="wrap"><a href="${prefix}/about">About</a> · <a href="${prefix}/help">Help</a> · <a href="${prefix}/contact">Contact</a> · <a href="${prefix}/privacy-policy">Privacy</a> · <a href="${prefix}/terms">Terms</a> · <a href="${prefix}/disclosure">Disclosure</a></div></footer>
  <script src="/assets/nexdo-experience.js" defer></script>
  <script src="/assets/mobile-nav.js" defer></script>
  <script src="/assets/consent.js" defer></script>
</body>
</html>`;
}

async function renderFromD1(env, request, url) {
  if (!env || !env.DB) return null;
  const normalized = normalizePath(url.pathname);
  const canon = normalized === "/" ? "/" : `${normalized}/`;
  const hasCacheApi = request.method === "GET" && typeof caches !== "undefined" && caches.default;
  const cacheKey = hasCacheApi ? new Request(`${url.origin}${canon}`, { method: "GET" }) : null;
  if (cacheKey) {
    const cached = await caches.default.match(cacheKey);
    if (cached) return cached;
  }
  const appRow = await env.DB.prepare(
    "SELECT slug,locale,vertical,category,canonical_path,title,meta_description,summary,benefits,install_guide,limitations,official_url,logo_url,schema_json,published_date FROM apps WHERE canonical_path = ? LIMIT 1"
  ).bind(canon).first();
  if (appRow) {
    const resp = new Response(request.method === "HEAD" ? null : renderD1AppHtml(appRow), {
      status: 200,
      headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "public, max-age=3600", "X-NEXDO-Source": "d1" },
    });
    if (cacheKey) await caches.default.put(cacheKey, resp.clone());
    return resp;
  }
  const articleRow = await env.DB.prepare(
    "SELECT slug,locale,canonical_path,title,meta_description,body_html,cover_light,cover_dark,published_date FROM articles WHERE canonical_path = ? LIMIT 1"
  ).bind(canon).first();
  if (articleRow) {
    const resp = new Response(request.method === "HEAD" ? null : renderD1ArticleHtml(articleRow), {
      status: 200,
      headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "public, max-age=3600", "X-NEXDO-Source": "d1" },
    });
    if (cacheKey) await caches.default.put(cacheKey, resp.clone());
    return resp;
  }
  return null;
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const isRead = request.method === "GET" || request.method === "HEAD";

    // 1. Legacy / alternate host -> canonical host.
    //    If the path also has a canonical redirect target, jump directly in 1 hop.
    if (isRead && LEGACY_HOSTS.has(url.hostname)) {
      const mapped = resolveDestination(url.pathname);
      return redirect(mapped ?? url.pathname, url.search);
    }

    // Only GET/HEAD are redirect candidates; everything else goes to assets.
    if (!isRead) {
      return env.ASSETS.fetch(request);
    }

    // 2. Redirect map lookup on canonical host (or local/preview hosts).
    const destination = resolveDestination(url.pathname);
    if (destination !== null) {
      return redirect(destination, url.search);
    }

    // 3. Serve static asset, optional D1 health check, then D1 dynamic catalog (when bound), else render 404.
    const assetResponse = await env.ASSETS.fetch(request);
    if (assetResponse.status !== 404) {
      return assetResponse;
    }
    if (url.pathname === "/_nexdo/d1-health") {
      if (!env || !env.DB) {
        return new Response(JSON.stringify({ ok: false, db_bound: false }), {
          status: 503,
          headers: {
            "Content-Type": "application/json; charset=utf-8",
            "Cache-Control": "no-store",
            "X-Robots-Tag": "noindex, nofollow",
            "X-NEXDO-DB": "unbound",
          },
        });
      }
      const counts = await env.DB.prepare(
        "SELECT (SELECT COUNT(*) FROM apps) AS apps, (SELECT COUNT(*) FROM articles) AS articles"
      ).first();
      return new Response(
        JSON.stringify({
          ok: true,
          db_bound: true,
          database: "nexdo-catalog",
          apps: Number(counts?.apps ?? 0),
          articles: Number(counts?.articles ?? 0),
        }),
        {
          status: 200,
          headers: {
            "Content-Type": "application/json; charset=utf-8",
            "Cache-Control": "no-store",
            "X-Robots-Tag": "noindex, nofollow",
            "X-NEXDO-DB": "bound",
          },
        }
      );
    }
    const dynamicResponse = await renderFromD1(env, request, url);
    if (dynamicResponse) {
      return dynamicResponse;
    }
    for (const notFoundPath of ["/404", "/404.html"]) {
      const notFoundPage = await env.ASSETS.fetch(new Request(new URL(notFoundPath, url.origin)));
      if (notFoundPage.ok) {
        return new Response(request.method === "HEAD" ? null : notFoundPage.body, {
          status: 404,
          headers: new Headers(notFoundPage.headers),
        });
      }
    }
    return assetResponse;
  },
};
