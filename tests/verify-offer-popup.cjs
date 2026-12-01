const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const base=(process.env.OFFER_TEST_BASE||'http://127.0.0.1:8765').replace(/\/$/,'');
(async()=>{const browser=await chromium.launch();try{
 for(const [path,width,theme] of [['/',1366,'dark'],['/fr/',390,'light'],['/ar/',390,'dark']]){
  const page=await browser.newPage({viewport:{width,height:820},reducedMotion:'reduce'});
  await page.addInitScript(()=>localStorage.setItem('nexdo-cookie-consent-v1','reject'));
  await page.route('**/*',r=>new URL(r.request().url()).origin===new URL(base).origin?r.continue():r.abort());
  await page.goto(base+path,{waitUntil:'domcontentloaded'});
  await page.evaluate(theme=>{document.documentElement.dataset.theme=theme},theme);
  const popup=page.locator('[data-nexdo-offer-popup]');
  const banner=page.locator('[data-nexdo-sponsored]');
  await banner.waitFor();
  assert.equal(await popup.count(),0,'No immediate popup');
  await popup.waitFor({state:'visible',timeout:15000});
  assert.equal(await banner.count(),1,'One existing sponsored banner');
  assert.equal(await popup.locator('a').getAttribute('target'),'_blank');
  assert((await popup.locator('a').getAttribute('rel')).includes('sponsored'));
  assert.equal(await popup.locator('a').getAttribute('href'),'https://hub.hoprly.com/s?p=o0J6y2e3W0TU7Js');
  assert(await popup.locator('.nexdo-offer-popup-wall .nexdo-hero-column').count()>0,'Hero animation background missing');
  await popup.locator('.nexdo-offer-gift svg').waitFor({state:'visible',timeout:15000});
  await page.waitForFunction(()=>document.querySelector('[data-nexdo-offer-popup]')?.dataset.giftReady==='1');
  const gift=await popup.locator('.nexdo-offer-gift svg').evaluate(svg=>({paths:svg.querySelectorAll('path').length,viewBox:svg.getAttribute('viewBox')}));
  assert(gift.paths>10&&gift.viewBox,'Original vector gift not rendered');

  const b=await popup.boundingBox();assert(b&&b.x>=0&&b.y>=0&&b.x+b.width<=width+1&&b.y+b.height<=821,'Popup outside viewport');
  assert.equal(page.context().pages().length,1,'No unsolicited external tab');
  await popup.locator('.nexdo-offer-popup-close').click();assert.equal(await popup.count(),0);
  await page.reload({waitUntil:'domcontentloaded'});await page.waitForTimeout(5500);assert.equal(await popup.count(),0,'No repeated offer in same tab session');
  await page.close();
 }
 const page=await browser.newPage({reducedMotion:'reduce'});await page.addInitScript(()=>localStorage.setItem('nexdo-cookie-consent-v1','reject'));
 await page.route('**/*',r=>new URL(r.request().url()).origin===new URL(base).origin?r.continue():r.abort());
 await page.goto(base+'/mobile/',{waitUntil:'domcontentloaded'});await page.waitForTimeout(5500);
 assert.equal(await page.locator('[data-nexdo-offer-popup]').count(),0,'Homepage only');
 await page.close();
 console.log('PASS: optional delayed home popup in EN/FR/AR, PC/mobile, dismissal, once per tab, no automatic external tabs');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
