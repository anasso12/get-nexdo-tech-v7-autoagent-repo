const {chromium}=require('playwright');const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch();try{
for(const width of [320,390,1366]){
const ctx=await browser.newContext({viewport:{width,height:900},reducedMotion:'reduce'});
const page=await ctx.newPage();await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
for(const path of ['/','/latest/','/security-tools.html','/mobile/','/games/','/fr/','/ar/']){
 await page.goto('http://127.0.0.1:8765'+path);
 await page.locator('.header .nexdo-theme-toggle').waitFor();
 await page.evaluate(()=>localStorage.setItem('nexdo-cookie-consent-v1','reject'));
 const toolbar=page.locator('main :is(.toolbar,.v-toolbox)').first();
 if(path==='/'||path==='/ar/'||path==='/fr/'){
  assert(await toolbar.isHidden(),'Homepage secondary filters must be hidden');
  assert(await page.locator('#osFilter').isHidden());
  assert(await page.locator('#sortFilter').isHidden());
  assert.equal(await page.locator('.nexdo-catalog-search--desktop').count(),1);
  continue;
 }
 await toolbar.waitFor();
 await page.waitForFunction(()=>getComputedStyle(document.querySelector('main select')).backgroundImage.includes('data:image/svg+xml'));
 for(const theme of ['light','dark']){
 await page.evaluate(t=>document.documentElement.dataset.theme=t,theme);
 const d=await toolbar.evaluate(e=>({width:e.clientWidth,scroll:e.scrollWidth,controls:[...e.querySelectorAll('input,select')].filter(c=>getComputedStyle(c).display!=='none').map(c=>({height:c.getBoundingClientRect().height,bg:getComputedStyle(c).backgroundColor,radius:getComputedStyle(c).borderRadius,icon:getComputedStyle(c).backgroundImage,overflow:c.getBoundingClientRect().right>document.documentElement.clientWidth+1}))}));
 assert(d.scroll<=d.width+1,JSON.stringify(d));
 for(const c of d.controls){assert(c.height>=44);assert.equal(c.radius,'12px');assert(c.icon.includes('data:image/svg+xml'));assert(!c.overflow);assert.equal(c.bg,theme==='dark'?'rgb(25, 27, 32)':'rgb(255, 255, 255)')}
 }
 assert.equal(await page.locator('.v-game-tabs').count(),0);
 const filter=page.locator('#v-filter,#osFilter').first();
 for(const value of ['Windows','macOS','Linux','Android','iOS','TV'])assert.equal(await filter.locator('option[value="'+value+'"]').count(),1);
 assert(await filter.locator('optgroup').count()>=2);
 if(path==='/games/'){
  for(const value of ['group:mobile','group:pc','group:tv','iOS','Android','TV']){
   await filter.selectOption(value);
   const wrong=await page.locator('#v-grid .v-card:not([hidden])').evaluateAll((cards,v)=>cards.filter(c=>v.startsWith('group:')?!(c.dataset.gamePlatforms||'').split(' ').includes(v.slice(6)):!(c.dataset.filterPlatforms||'').split('|').includes(v)).length,value);
   assert.equal(wrong,0,'Unmatched cards for '+value);
  }
  await filter.selectOption('all');
 }
 if(path==='/games/'){const search=page.locator('#v-search');await search.fill('zzznomatch987');await page.waitForFunction(()=>[...document.querySelectorAll('#v-grid .v-card')].every(c=>c.hidden));await search.fill('')}
 if(path==='/latest/'){const sort=page.locator('#sortFilter');await sort.selectOption('az');assert.equal(await sort.inputValue(),'az')}
 if(path==='/'||path==='/ar/')assert(await page.locator('#searchInput').isHidden());
}
await ctx.close();
}console.log('Unified filters: responsive, themed, native selection and search verified');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
