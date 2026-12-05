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

    // 3. Serve the asset or render the genuine 404 page with status 404.
    const assetResponse = await env.ASSETS.fetch(request);
    if (assetResponse.status !== 404) {
      return assetResponse;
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
