const {chromium}=require('playwright');const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch();try{
 for(const mobile of [true,false]){
 const context=await browser.newContext({viewport:mobile?{width:360,height:800}:{width:1366,height:900},isMobile:mobile,hasTouch:mobile,reducedMotion:'reduce'});
 const page=await context.newPage();await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
 await page.goto('http://127.0.0.1:8765/');await page.evaluate(()=>localStorage.setItem('nexdo-cookie-consent-v1','reject'));await page.reload();
 const rails=page.locator('.nexdo-featured-rail');const count=await rails.count();assert(count>=3&&count<=7);
 for(let i=0;i<count;i++){
 const rail=rails.nth(i);await rail.scrollIntoViewIfNeeded();await rail.evaluate(e=>e.scrollLeft=0);
 const r=await rail.boundingBox(),x=r.x+r.width*.83,y=r.y+r.height*.45;
 if(mobile){const cdp=await context.newCDPSession(page);await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x,y}]});for(let k=1;k<=12;k++){await cdp.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:x-r.width*.045*k,y}]});await page.waitForTimeout(18)}await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});await cdp.detach()}
 else{await page.mouse.move(x,y);await page.mouse.down();await page.mouse.move(x-r.width*.55,y,{steps:12});await page.mouse.up()}
 await page.waitForFunction(i=>document.querySelectorAll('.nexdo-featured-rail')[i].scrollLeft>10,i);
 assert.equal(new URL(page.url()).pathname,'/');
 }
 if(mobile){const footer=await page.locator('.nexdo-footer-layout').evaluate(e=>{const nav=e.querySelector('nav:last-child');return {columns:getComputedStyle(nav).gridTemplateColumns.split(' ').length,width:e.clientWidth,scroll:e.scrollWidth}});assert.equal(footer.columns,2);assert(footer.scroll<=footer.width+1)}
 await context.close();
 }
 console.log('Manual swipe/drag on all featured rails and compact footer verified');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
