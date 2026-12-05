/* site/assets/legal-page-init.js
 *
 * MUST be loaded synchronously in <head>, BEFORE stylesheets and body content:
 *
 *   <script src="/assets/legal-page-init.js"></script>
 *   <link rel="stylesheet" href="/assets/page-quality.css">
 *
 * Sets data-legal-page, dir/lang, and theme attributes on <html> during <head>
 * parsing so single-column layout and theme colors apply at first paint with
 * zero flash of the legacy layout or wrong color scheme.
 */
(function () {
  "use strict";

  var LEGAL_PAGES = [
    "/about",
    "/help",
    "/contact",
    "/editorial-policy",
    "/privacy-policy",
    "/terms",
    "/cookie-policy",
    "/disclosure",
    "/copyright",
    "/disclaimer"
  ];

  var LOCALES = ["/ar", "/fr"];

  function normalize(pathname) {
    var p = pathname.toLowerCase();
    if (p.length > 1 && p.charAt(p.length - 1) === "/") p = p.slice(0, -1);
    if (p.slice(-5) === ".html") p = p.slice(0, -5);
    return p;
  }

  function stripLocale(p) {
    for (var i = 0; i < LOCALES.length; i++) {
      var loc = LOCALES[i];
      if (p === loc) return "/";
      if (p.indexOf(loc + "/") === 0) return p.slice(loc.length);
    }
    return p;
  }

  try {
    var rawPath = window.location.pathname.toLowerCase();
    var path = stripLocale(normalize(rawPath));

    if (LEGAL_PAGES.indexOf(path) === -1) return;

    var html = document.documentElement;
    html.setAttribute("data-legal-page", path.slice(1));

    if (rawPath === "/ar" || rawPath.indexOf("/ar/") === 0) {
      html.setAttribute("dir", "rtl");
      html.setAttribute("lang", "ar");
    } else if (rawPath === "/fr" || rawPath.indexOf("/fr/") === 0) {
      html.setAttribute("dir", "ltr");
      html.setAttribute("lang", "fr");
    }

    // Match NEXDO's primary theme key ("nexdo-theme"), with fallback to "theme" / OS.
    var stored = null;
    try {
      stored = localStorage.getItem("nexdo-theme") || localStorage.getItem("theme");
    } catch (e) {
      /* private mode */
    }
    var resolved = "light";
    if (stored === "dark" || stored === "light") {
      resolved = stored;
    } else if (stored === "system" || !stored) {
      if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
        resolved = stored === "system" ? "dark" : "light";
      }
    }
    html.setAttribute("data-theme", resolved);
    html.style.colorScheme = resolved;
  } catch (e) {
    /* Never let this block rendering. */
  }
})();
