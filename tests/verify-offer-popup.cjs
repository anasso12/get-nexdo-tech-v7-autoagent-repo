const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch();try{
 for(const path of ['/','/fr/','/ar/','/mobile/']){
  const page=await browser.newPage({viewport:{width:390,height:820},reducedMotion:'reduce'});
  await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
  await page.goto('http://127.0.0.1:8765'+path);
  await page.waitForTimeout(6500);
  assert.equal(await page.locator('[data-nexdo-offer-popup]').count(),0,'No unsolicited offer popup');
  const banners=page.locator('[data-nexdo-sponsored]');
  assert.equal(await banners.count(),1,'Exactly one banner');
  assert.equal(await banners.locator('a').getAttribute('target'),'_blank');
  assert((await banners.locator('a').getAttribute('rel')).includes('sponsored'));
  assert.equal(page.context().pages().length,1,'No automatic external tab');
  await page.close();
 }
 console.log('PASS: only opt-in under-hero offers, no automatic popup');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
