const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({headless:true});
 try {
  for(const mobile of [true,false]){
   const context=await browser.newContext({viewport:mobile?{width:360,height:800}:{width:1366,height:900},isMobile:mobile,hasTouch:mobile,reducedMotion:'reduce'});
   const page=await context.newPage();
   await page.route('**/*',route=>{const u=new URL(route.request().url());return u.hostname==='127.0.0.1'?route.continue():route.abort()});
   await page.goto('http://127.0.0.1:8765/',{waitUntil:'domcontentloaded'});
   await page.evaluate(()=>{localStorage.setItem('nexdo-theme','light');localStorage.setItem('nexdo-cookie-consent-v1','reject')});
   await page.reload({waitUntil:'domcontentloaded'});
   const track=page.locator('.home-category-track').first();
   const card=track.locator('.nexdo-brand-flip').first();
   await card.waitFor();
   await track.scrollIntoViewIfNeeded();
   assert(await track.evaluate(e=>e.scrollWidth>e.clientWidth),'rail has no scrollable width');
   if(mobile)await card.tap();else await card.hover();
   await card.locator('.nexdo-flip-download').waitFor({state:'visible'});
   const colors=await card.evaluate(e=>{const a=e.querySelector('.nexdo-flip-download'),p=e.querySelector('.nexdo-flip-description');return {button:getComputedStyle(a).color,background:getComputedStyle(a).backgroundColor,description:getComputedStyle(p).color,touch:getComputedStyle(e).touchAction,text:a.textContent}});
   assert.equal(colors.button,'rgb(255, 255, 255)');assert.equal(colors.description,'rgb(255, 255, 255)');assert.equal(colors.background,'rgb(23, 101, 237)');assert(colors.text.includes('Download'));assert(colors.touch.includes('pan-x')||colors.touch==='auto');
   const arrow=page.locator('.home-slider-next').first();await arrow.click();
   await page.waitForFunction(()=>document.querySelector('.home-category-track').scrollLeft>10);
   await track.evaluate(e=>e.scrollLeft=0);
   if(mobile){
    const cdp=await context.newCDPSession(page),r=await track.boundingBox();
    const x=r.x+r.width*.8,y=r.y+r.height*.45;
    await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x,y}]});
    for(let i=1;i<=12;i++){await cdp.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:x-i*r.width*.045,y}]});await page.waitForTimeout(18)}
    await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
    await page.waitForFunction(()=>document.querySelector('.home-category-track').scrollLeft>10);
   }else{
    const r=await track.boundingBox(),y=r.y+r.height*.4;
    await page.mouse.move(r.x+r.width*.8,y);await page.mouse.down();await page.mouse.move(r.x+r.width*.3,y,{steps:12});await page.mouse.up();
    await page.waitForFunction(()=>document.querySelector('.home-category-track').scrollLeft>10);
   }
   console.log(mobile?'Mobile touch + arrow + light contrast passed':'Desktop mouse drag + arrow + light contrast passed');
   await context.close();
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
