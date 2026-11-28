const {chromium}=require('playwright');const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch();try{
 for(const width of [320,390,1366])for(const locale of ['','fr/','ar/']){
  const context=await browser.newContext({viewport:{width,height:850},reducedMotion:'reduce'});
  const page=await context.newPage();await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
  await page.goto('http://127.0.0.1:8765/'+locale);const faq=page.locator('.nexdo-faq-grid'),panel=page.locator('.nexdo-cookie-panel');
  await faq.waitFor();await panel.waitFor();
  assert.equal(await faq.locator('details').count(),9);
  for(const theme of ['light','dark']){
   await page.evaluate(t=>document.documentElement.dataset.theme=t,theme);
   assert.equal(await faq.evaluate(e=>getComputedStyle(e).gridTemplateColumns.split(' ').length),width<=690?1:3);
   const geometry=await panel.evaluate(e=>({left:e.getBoundingClientRect().left,right:e.getBoundingClientRect().right,viewport:document.documentElement.clientWidth,buttons:[...e.querySelectorAll('button')].map(b=>({whiteSpace:getComputedStyle(b).whiteSpace,scroll:b.scrollWidth,width:b.clientWidth}))}));
   assert(geometry.left>=0&&geometry.left<=20&&geometry.right<=geometry.viewport,JSON.stringify(geometry));
   for(const b of geometry.buttons){assert.equal(b.whiteSpace,'nowrap');assert(b.scroll<=b.width+1,JSON.stringify(b))}
  }
  assert.equal(await page.locator('head script[data-nexdo-meta-pixel="1129371743022058"][type="text/plain"]').count(),1);
  assert.equal(await page.evaluate(()=>typeof window.fbq),'undefined');
  await panel.locator('button').first().click();assert(await panel.isHidden());
  assert.equal(await page.evaluate(()=>typeof window.fbq),'undefined');
  await page.locator('[data-nexdo-cookie-preferences]').click();assert(await panel.isVisible());
  await panel.locator('button').first().click();await faq.locator('summary').first().click();assert(await faq.locator('details').first().getAttribute('open')!==null);
  const homeQuestions=await faq.locator('summary').allTextContents();
  for(const suffix of ['security-tools.html','productivity-apps.html','creative-software.html','system-utilities.html','developer-tools.html','mobile/','games/','latest/','about.html','privacy-policy.html','apps/avast-free-antivirus/']){
   await page.goto('http://127.0.0.1:8765/'+locale+suffix);
   const general=page.locator('.nexdo-prefooter-faq .nexdo-faq-grid');
   await general.waitFor();assert.equal(await general.count(),1);
   assert.equal(await general.locator('details').count(),9);
   assert.deepEqual(await general.locator('summary').allTextContents(),homeQuestions);
   assert(await general.evaluate(e=>e.closest('section').nextElementSibling?.matches('.nexdo-footer-trust')&&e.closest('section').nextElementSibling.nextElementSibling?.matches('footer')));
   if(suffix.startsWith('apps/'))assert.equal(await page.locator('.nexdo-guide-faq details').count(),5);
   for(const theme of ['light','dark']){
    await page.evaluate(t=>document.documentElement.dataset.theme=t,theme);
    assert.equal(await general.evaluate(e=>getComputedStyle(e).gridTemplateColumns.split(' ').length),width<=690?1:3);
   }
   await general.locator('summary').first().click();assert(await general.locator('details').first().evaluate(e=>e.open));
  }
  await page.locator('[data-nexdo-cookie-preferences]').click();
  await panel.locator('button').last().click();
  await page.waitForFunction(()=>typeof window.fbq==='function');
  assert.equal(await page.evaluate(()=>window.fbq.queue.filter(x=>x[0]==='track'&&x[1]==='PageView').length),1);
  assert.equal(await page.evaluate(()=>window.fbq.queue.filter(x=>x[0]==='init'&&x[1]==='1129371743022058').length),1);
  await page.locator('[data-nexdo-cookie-preferences]').click();
  await Promise.all([page.waitForEvent('load'),panel.locator('button').first().click()]);
  assert.equal(await page.evaluate(()=>typeof window.fbq),'undefined');
  await context.close();
 }console.log('Nine FAQs, responsive grid, cookie positioning, label fit and consent controls verified');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
