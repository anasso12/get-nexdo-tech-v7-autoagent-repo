const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch();try{
 for(const [path,width,theme] of [['/',1366,'dark'],['/fr/',390,'light'],['/ar/',390,'dark']]){
  const page=await browser.newPage({viewport:{width,height:820},reducedMotion:'reduce'});
  await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
  await page.goto('http://127.0.0.1:8765'+path);
  await page.evaluate(theme=>{document.documentElement.dataset.theme=theme;const panel=document.querySelector('.nexdo-cookie-panel');if(panel)panel.hidden=true},theme);
  const popup=page.locator('[data-nexdo-offer-popup]');
  await page.waitForTimeout(2500);assert.equal(await popup.count(),0,'Popup must not show early');
  await popup.waitFor({timeout:10000});
  assert.equal(await page.locator('[data-nexdo-sponsored]').count(),1);
  assert.equal(await popup.locator('a').getAttribute('target'),'_blank');
  assert.equal(await popup.locator('a').getAttribute('href'),'https://hub.hoprly.com/s?p=o0J6y2e3W0TU7Js');
  assert(await popup.locator('.nexdo-offer-popup-wall .nexdo-hero-column').count()>0);
  const b=await popup.boundingBox();assert(b.x>=0&&b.y>=0&&b.x+b.width<=width+1);
  assert.equal(page.context().pages().length,1,'No automatic external tab');
  await popup.locator('.nexdo-offer-popup-close').click();assert.equal(await popup.count(),0);
  await page.reload();await page.waitForTimeout(5500);assert.equal(await popup.count(),0,'No repeated popup in same session');
  await page.close();
 }
 const category=await browser.newPage();await category.goto('http://127.0.0.1:8765/mobile/');await category.waitForTimeout(5500);assert.equal(await category.locator('[data-nexdo-offer-popup]').count(),0);await category.close();
 console.log('PASS: delayed optional homepage popup, localization, viewport fit, dismiss, once per session, no automatic external tab');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
