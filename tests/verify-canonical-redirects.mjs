import assert from 'node:assert/strict';
import fs from 'node:fs';
import worker from '../worker/redirects.mjs';
import { aliases } from '../worker/canonical-aliases.mjs';

const cfg = JSON.parse(fs.readFileSync(new URL('../wrangler.jsonc', import.meta.url), 'utf8'));
const redirectMap = JSON.parse(fs.readFileSync(new URL('../worker/redirect-map.json', import.meta.url), 'utf8'));

assert.equal(cfg.main, 'worker/redirects.mjs');
assert.equal(cfg.workers_dev, false);
assert.equal(cfg.assets.binding, 'ASSETS');
assert.equal(cfg.assets.html_handling, 'auto-trailing-slash');
assert.equal(cfg.assets.not_found_handling, 'none');
const d1DetailPrefixes = [
  '/apps/*', '/fr/apps/*', '/ar/apps/*',
  '/mobile/apps/*', '/fr/mobile/apps/*', '/ar/mobile/apps/*',
  '/games/apps/*', '/fr/games/apps/*', '/ar/games/apps/*',
  '/wordpress-plugins/apps/*', '/fr/wordpress-plugins/apps/*', '/ar/wordpress-plugins/apps/*',
  '/ai-tools/apps/*', '/fr/ai-tools/apps/*', '/ar/ai-tools/apps/*',
  '/mcp/apps/*', '/fr/mcp/apps/*', '/ar/mcp/apps/*',
  '/browser-extensions/apps/*', '/fr/browser-extensions/apps/*', '/ar/browser-extensions/apps/*',
  '/tv-apps/apps/*', '/fr/tv-apps/apps/*', '/ar/tv-apps/apps/*',
  '/blog/*', '/fr/blog/*', '/ar/blog/*',
];
const hasD1 = Array.isArray(cfg.d1_databases) && cfg.d1_databases.some(d => d.binding === 'DB');
assert.deepEqual(cfg.assets.run_worker_first, hasD1 ? [...aliases, ...d1DetailPrefixes] : aliases);
assert.equal(aliases.length, 5);

let calls = 0;
const env = {
  ASSETS: {
    fetch: async req => {
      calls++;
      return new Response(new URL(req.url).pathname, { status: 200 });
    },
  },
};

// 1. Five exact .html aliases across nexdo.tech, get.nexdo.tech, www.nexdo.tech
for (const host of ['nexdo.tech', 'get.nexdo.tech', 'www.nexdo.tech']) {
  for (const p of aliases) {
    for (const method of ['GET', 'HEAD']) {
      const r = await worker.fetch(new Request('https://' + host + p + '?a=1&utm_source=test', { method }), env);
      assert.equal(r.status, 301);
      assert.equal(r.headers.get('location'), 'https://nexdo.tech' + p.slice(0, -5) + '?a=1&utm_source=test');
    }
  }
}

// 2. Scalable redirect-map.json across EN/FR/AR and both slash variants
const keys = Object.keys(redirectMap);
assert(keys.length >= 350, `Expected >=350 base redirect entries, got ${keys.length}`);
let checkedRedirectRequests = 0;
for (const key of keys) {
  const target = redirectMap[key];
  assert(!Object.prototype.hasOwnProperty.call(redirectMap, target.replace(/\/$/, '')), `Chain detected: ${key} -> ${target}`);
  for (const locale of ['', '/fr', '/ar']) {
    for (const suffix of key.endsWith('.html') ? [''] : ['', '/']) {
      const reqPath = `${locale}${key}${suffix}?utm_source=verify&page=2`;
      const r = await worker.fetch(new Request('https://nexdo.tech' + reqPath, { method: 'GET' }), env);
      assert.equal(r.status, 301, `Expected 301 for ${reqPath}, got ${r.status}`);
      assert.equal(r.headers.get('location'), `https://nexdo.tech${locale}${target}?utm_source=verify&page=2`);
      checkedRedirectRequests++;
    }
  }
}
assert(checkedRedirectRequests > 2000, `Expected >2000 redirect variants tested, got ${checkedRedirectRequests}`);

// 3. Legacy host redirects for unmapped paths
for (const legacyHost of ['get.nexdo.tech', 'www.nexdo.tech']) {
  const r = await worker.fetch(new Request(`https://${legacyHost}/privacy-policy?ref=legacy`), env);
  assert.equal(r.status, 301);
  assert.equal(r.headers.get('location'), 'https://nexdo.tech/privacy-policy?ref=legacy');
}

assert.equal(calls, 0);

// 4. Static assets and non-mapped paths fall through to env.ASSETS.fetch()
for (const p of ['/', '/ads.txt', '/robots.txt', '/sitemap.xml', '/mobile/', '/assets/site.js', '/developer-tools', '/unknown.html']) {
  const r = await worker.fetch(new Request('https://nexdo.tech' + p), env);
  assert.equal(await r.text(), p);
}
assert.equal(calls, 8);

// 5. Non-GET/HEAD requests fall through to env.ASSETS.fetch()
const postResp = await worker.fetch(new Request('https://nexdo.tech/developer-tools.html', { method: 'POST' }), env);
assert.equal(await postResp.text(), '/developer-tools.html');
assert.equal(calls, 9);

// 6. Genuine 404 paths render the custom /404 page with HTTP 404 status
const notFoundEnv = {
  ASSETS: {
    fetch: async req => {
      const p = new URL(req.url).pathname;
      if (p === '/404') return new Response('NEXDO · HTTP 404', { status: 200, headers: { 'content-type': 'text/html' } });
      return new Response('missing', { status: 404 });
    },
  },
};
const missingResp = await worker.fetch(new Request('https://nexdo.tech/definitely-missing-page-xyz/'), notFoundEnv);
assert.equal(missingResp.status, 404);
assert.match(await missingResp.text(), /NEXDO · HTTP 404/);

console.log(`PASS: 30 exact alias checks, ${checkedRedirectRequests} scalable locale/slash redirects, legacy host redirects, custom 404 preservation, and 9 asset/POST delegations.`);
