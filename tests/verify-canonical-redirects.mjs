import assert from 'node:assert/strict';
import fs from 'node:fs';
import worker from '../worker/canonical-redirects.mjs';
import {aliases} from '../worker/canonical-aliases.mjs';
const cfg=JSON.parse(fs.readFileSync(new URL('../wrangler.jsonc',import.meta.url),'utf8'));
assert.equal(cfg.assets.binding,'ASSETS');
assert.equal(cfg.assets.html_handling,'auto-trailing-slash');
assert.equal(cfg.assets.not_found_handling,'404-page');
assert.deepEqual(cfg.assets.run_worker_first,aliases);
assert.equal(aliases.length,5);
let calls=0;
const env={ASSETS:{fetch:async req=>{calls++;return new Response(new URL(req.url).pathname,{status:200});}}};
for(const host of ['nexdo.tech','get.nexdo.tech','www.nexdo.tech'])for(const p of aliases)for(const method of ['GET','HEAD']){
 const r=await worker.fetch(new Request('https://'+host+p+'?a=1&utm_source=test',{method}),env);
 assert.equal(r.status,301);
 assert.equal(r.headers.get('location'),'https://nexdo.tech'+p.slice(0,-5)+'?a=1&utm_source=test');
}
assert.equal(calls,0);
for(const p of ['/','/ads.txt','/robots.txt','/sitemap.xml','/mobile/','/assets/site.js','/developer-tools','/unknown.html']){
 const r=await worker.fetch(new Request('https://nexdo.tech'+p),env);
 assert.equal(await r.text(),p);
}
assert.equal(calls,8);
console.log('PASS: 30 exact permanent redirects with preserved queries; 8 unrelated requests delegated to static assets.');
