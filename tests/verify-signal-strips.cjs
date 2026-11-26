const {chromium}=require('playwright');const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch();try{
 for(const width of [360,1366]){const context=await browser.newContext({viewport:{width,height:900},reducedMotion:'reduce'});const page=await context.newPage();await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
 await page.goto('http://127.0.0.1:8765/');await page.locator('.nexdo-footer-trust.nexdo-signal-strip').waitFor();
 for(const theme of ['light','dark']){
 await page.evaluate(t=>{document.documentElement.dataset.theme=t},theme);
 const data=await page.locator('.nexdo-signal-strip').evaluateAll(els=>els.map(e=>({width:e.getBoundingClientRect().width,viewport:document.documentElement.clientWidth,children:e.children.length,columns:getComputedStyle(e).gridTemplateColumns.split(' ').length,background:getComputedStyle(e).backgroundColor})));
 assert.equal(data.length,2);for(const d of data){assert(Math.abs(d.width-d.viewport)<2,JSON.stringify(d));assert.equal(d.children,3);assert.equal(d.columns,3);assert.notEqual(d.background,'rgba(0, 0, 0, 0)')}
 assert.equal(await page.locator('[data-metric-kind="future-goal"] .nexdo-split-number').getAttribute('aria-label'),'8 million downloads goal for 2027');
 }
 for(const route of ['/','/fr/','/ar/','/security-tools.html','/mobile/','/games/','/latest/','/about.html','/privacy-policy.html','/apps/avast-free-antivirus/']){
  await page.goto('http://127.0.0.1:8765'+route);
  const strip=page.locator('.nexdo-footer-trust.nexdo-signal-strip');
  await strip.waitFor();assert.equal(await strip.count(),1,route);
  for(const theme of ['light','dark']){
   await page.evaluate(t=>{document.documentElement.dataset.theme=t},theme);
   const d=await strip.evaluate(e=>({next:e.nextElementSibling?.matches('footer.nexdo-pro-footer'),width:e.getBoundingClientRect().width,viewport:document.documentElement.clientWidth,children:e.children.length,columns:getComputedStyle(e).gridTemplateColumns.split(' ').length,icons:e.querySelectorAll('svg').length,background:getComputedStyle(e).backgroundColor}));
   assert(d.next,route+' must be directly before footer');assert(Math.abs(d.width-d.viewport)<2,JSON.stringify(d));assert.equal(d.children,3);assert.equal(d.columns,3);assert.equal(d.icons,3);assert.notEqual(d.background,'rgba(0, 0, 0, 0)');
  }
  if(/^\/(?:fr\/|ar\/)?$/.test(route))assert(await strip.evaluate(e=>{const faq=document.querySelector('.nexdo-prefooter-faq');return faq&&!!(faq.compareDocumentPosition(e)&Node.DOCUMENT_POSITION_FOLLOWING)}),route+' FAQ must precede strip');
 }
 await context.close();
 }console.log('Both signal strips: full width, 3 columns, light/dark, mobile/desktop verified');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
