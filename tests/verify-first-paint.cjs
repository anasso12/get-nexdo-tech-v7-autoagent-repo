const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch();try{
 for(const width of [390,1366])for(const theme of ['light','dark']){
  const context=await browser.newContext({viewport:{width,height:850},reducedMotion:'reduce'});
  await context.addInitScript(t=>localStorage.setItem('nexdo-theme',t),theme);
  const page=await context.newPage();
  let release,gate;
  await page.route('**/*',async r=>{
   const u=new URL(r.request().url());
   if(u.hostname!=='127.0.0.1')return r.abort();
   if(u.pathname.includes('nexdo-critical-ui-'))await gate;
   return r.continue();
  });
  for(const path of ['/','/fr/mobile/','/ar/games/','/apps/blender/','/blog/']){
   gate=new Promise(resolve=>{release=resolve;});
   await page.goto('http://127.0.0.1:8765'+path,{waitUntil:'commit'});
   await page.locator('html.nexdo-ui-pending').waitFor({state:'attached',timeout:5000});
   assert.equal(await page.locator('html').getAttribute('data-theme'),theme);
   await page.locator('.header').waitFor({state:'attached'});
   try{
    const during=await page.locator('.header :is(.nav,.v-head)').evaluate(e=>({visibility:getComputedStyle(e).visibility,pending:document.documentElement.classList.contains('nexdo-ui-pending')}));
    assert.equal(during.pending,true,'Guard released before critical bundle: '+path);
    assert.equal(during.visibility,'hidden','Legacy navigation visible before final UI: '+path);
   }finally{release();}
   await page.locator('html.nexdo-ui-pending').waitFor({state:'detached',timeout:6000});
   await page.locator('.header .nexdo-theme-toggle').waitFor({state:'visible'});
   assert.equal(await page.locator('.nexdo-global-links a[href$="/blog/"]').count(),1);
   assert.equal(await page.locator('script[data-nexdo-critical-ui]').count(),1);
   assert.equal(await page.locator('.nexdo-catalog-search--desktop').count(),1);
   if(path==='/')assert.equal(await page.locator('.nexdo-showcase').count(),1);
   if(path.includes('mobile/')||path.includes('games/'))assert(await page.locator('.nexdo-directory-card').count()>0);
  }
  await context.close();
 }
 console.log('First-paint guard, localized navigation, theme and rendered catalog verified under delayed UI network.');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
