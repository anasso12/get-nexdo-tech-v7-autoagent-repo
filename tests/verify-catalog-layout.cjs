const {chromium}=require('playwright');const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch();try{
for(const width of [390,1366]){const mobile=width<961;const ctx=await browser.newContext({viewport:{width,height:900},isMobile:mobile,hasTouch:mobile,reducedMotion:'reduce'});const page=await ctx.newPage();await page.addInitScript(()=>localStorage.setItem('nexdo-cookie-consent-v1','reject'));await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
for(const path of ['/security-tools.html','/productivity-apps.html','/creative-software.html','/system-utilities.html','/developer-tools.html','/mobile/','/games/','/latest/']){
 await page.goto('http://127.0.0.1:8765'+path);const side=page.locator('.nexdo-category-sidebar');await side.waitFor();
 const card=page.locator('.nexdo-directory-tile').first();await card.waitFor();assert.equal(await card.locator('.nexdo-app-rating').count(),1);assert.equal(await card.locator('.nexdo-directory-desc').count(),1);
 await page.locator('.nexdo-directory-row').first().waitFor({state:'attached'});
 const hero=page.locator('main .nexdo-category-hero');
 const editorial=page.locator('.nexdo-editorial-grid');
 if(await page.locator('.guide-section .guide-list').count()){
  assert.equal(await editorial.count(),1);
  const result=await editorial.evaluate(e=>({columns:getComputedStyle(e.querySelector('.guide-list')).gridTemplateColumns.split(' ').length,all:[...e.querySelectorAll('.guide')].map(c=>({src:c.querySelector('.nexdo-editorial-media img')?.getAttribute('src'),detail:c.querySelector('.nexdo-editorial-detail')?.getAttribute('href'),official:c.querySelector('.nexdo-editorial-official')?.href,desc:c.querySelector('p')?.textContent}))}));
  assert.equal(result.columns,mobile?2:3);assert(result.all.length>0);assert(result.all.every(c=>c.src&&c.detail&&c.official&&c.desc),JSON.stringify(result));
 }
 await hero.waitFor();assert.equal(await hero.locator('h1').count(),1);
 assert.equal(await hero.locator('.nexdo-hero-column').count(),8);
 assert.equal(await page.locator('main .section-head h2').count(),0);
 const banner=await hero.evaluate(e=>({height:e.getBoundingClientRect().height,width:e.getBoundingClientRect().width,viewport:document.documentElement.clientWidth,wall:e.querySelector('.nexdo-hero-wall').getBoundingClientRect().width}));
 assert(Math.abs(banner.width-banner.viewport)<3,JSON.stringify(banner));assert(Math.abs(banner.wall-banner.width)<3,JSON.stringify(banner));
 assert(banner.height>=200&&banner.height<=330,JSON.stringify(banner));
 await page.locator('.nexdo-category-featured .nexdo-featured-row').first().waitFor();
 assert.deepEqual(await page.locator('.nexdo-category-featured .nexdo-featured-row').evaluateAll(rows=>rows.map(r=>r.dataset.category)),['pc','mobile','games','wordpress-plugins','ai-tools','mcp','browser-extensions','tv-apps']);
 assert(await page.locator('.nexdo-category-featured').evaluate(e=>{const s=document.querySelector('.nexdo-category-shell');return !!(s.compareDocumentPosition(e)&Node.DOCUMENT_POSITION_FOLLOWING)}));
 assert(await page.locator('.nexdo-directory-row:not(.nexdo-page-hidden)').count()<=8);
 for(const theme of ['light','dark']){
 await page.evaluate(t=>document.documentElement.dataset.theme=t,theme);
 const pos=await page.locator('.nexdo-category-shell').evaluate(e=>{const a=e.querySelector('#toolsGrid,#v-grid'),b=document.querySelector('.nexdo-category-sidebar'),x=a.getBoundingClientRect(),y=b.getBoundingClientRect(),tile=a.querySelector('.nexdo-directory-tile'),row=a.querySelector('.nexdo-directory-row'),c=tile.closest('.nexdo-directory-card'),img=tile.querySelector('img'),copy=tile.querySelector('.nexdo-directory-copy');return {right:y.left>=x.right-2,below:y.top>=x.bottom-2,atEnd:b===b.closest('main').lastElementChild,columns:getComputedStyle(a).gridTemplateColumns.split(' ').length,rows:[...a.querySelectorAll('.nexdo-directory-row')].map(r=>r.children.length),visibleWidth:row.clientWidth,cardWidth:c.getBoundingClientRect().width,background:getComputedStyle(c).backgroundColor,pseudo:getComputedStyle(c,'::before').content,left:img.getBoundingClientRect().left<copy.getBoundingClientRect().left,desc:getComputedStyle(copy.querySelector('p')).color,overflow:document.documentElement.scrollWidth>document.documentElement.clientWidth+1}});
 assert(pos.rows.every(n=>n<=10&&n>0),JSON.stringify(pos));assert.equal(pos.background,'rgba(0, 0, 0, 0)');assert.equal(pos.pseudo,'none');assert(pos.left);assert(!pos.overflow,JSON.stringify(pos));
 assert(mobile?pos.below&&pos.atEnd&&Math.abs(pos.cardWidth*2+10-pos.visibleWidth)<3:pos.right&&pos.columns===4,JSON.stringify(pos));
 }
 if(!mobile&&path==='/games/'){
 const next=page.locator('.nexdo-page-next');if(await next.isEnabled()&&await next.isVisible()){const first=await page.locator('.nexdo-directory-row:not(.nexdo-page-hidden) a').first().getAttribute('href');await next.click();assert(await page.locator('.nexdo-directory-row:not(.nexdo-page-hidden)').count()<=8);assert.notEqual(await page.locator('.nexdo-directory-row:not(.nexdo-page-hidden) a').first().getAttribute('href'),first);await page.locator('.nexdo-page-prev').click();assert.equal(await page.locator('.nexdo-directory-row:not(.nexdo-page-hidden) a').first().getAttribute('href'),first)}
 }
 if(mobile&&path==='/games/'){
 // A real native gesture on a visible, unobstructed rail; preserve the scrolling assertion.
 const row=page.locator('.nexdo-directory-row:not(.nexdo-page-hidden)').first();
 await row.evaluate(e=>{e.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'});e.scrollLeft=0});
 await page.waitForFunction(()=>{const e=document.querySelector('.nexdo-directory-row:not(.nexdo-page-hidden)');return e&&e.scrollWidth>e.clientWidth+10});
 const cdp=await ctx.newCDPSession(page);
 try{
  for(let attempt=0;attempt<3;attempt++){
   await row.evaluate(e=>{e.scrollIntoView({block:'center',inline:'nearest',behavior:'instant'});e.scrollLeft=0});
   const point=await row.evaluate(e=>{const r=e.getBoundingClientRect();for(const fy of [.5,.35,.65,.2,.8]){const y=r.top+r.height*fy,x=r.left+r.width*.82,endX=r.left+r.width*.18;if(y>0&&y<innerHeight&&[x,(x+endX)/2,endX].every(v=>e.contains(document.elementFromPoint(v,y))))return {x,y,endX}}return null});
   assert(point,'No unobstructed horizontal touch path on games rail');
   const {x,y,endX}=point;
   await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x,y}]});
   for(let k=1;k<=18;k++){await cdp.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:x+(endX-x)*k/18,y}]});await page.waitForTimeout(25)}
   await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});
   await page.waitForTimeout(450);
   if(await row.evaluate(e=>e.scrollLeft>10))break;
  }
 }finally{await cdp.detach()}
 const gesture=await row.evaluate(e=>({scrollLeft:e.scrollLeft,scrollWidth:e.scrollWidth,clientWidth:e.clientWidth,touchAction:getComputedStyle(e).touchAction,overflowX:getComputedStyle(e).overflowX}));
 assert(gesture.scrollLeft>10,'Native games rail swipe failed: '+JSON.stringify(gesture));
 assert.equal(new URL(page.url()).pathname,path);
 const search=page.locator('#v-search');await search.fill('Word Search');await page.waitForFunction(()=>[...document.querySelectorAll('.nexdo-directory-row')].every(r=>[...r.children].every(c=>!c.hidden)));
 await search.fill('');
 }
 }
 await page.goto('http://127.0.0.1:8765/');await page.locator('.nexdo-featured-direct .nexdo-app-rating').first().waitFor();assert.equal(await page.locator('.nexdo-category-sidebar').count(),0);
 const link=await page.locator('.nexdo-featured-direct').first().getAttribute('href');await page.goto('http://127.0.0.1:8765'+link);await page.locator('h1 + .nexdo-app-rating').waitFor();
 for(const detailLink of ['/apps/lobsterai/',...await (async()=>{await page.goto('http://127.0.0.1:8765/');return page.locator('.nexdo-featured-row[data-category="mobile"] a.nexdo-featured-direct,.nexdo-featured-row[data-category="games"] a.nexdo-featured-direct').evaluateAll(els=>[...new Map(els.map(a=>[a.closest('[data-category]').dataset.category,a.getAttribute('href')])).values()])})()]){
  await page.goto('http://127.0.0.1:8765'+detailLink);
  const recent=page.locator('.nexdo-detail-recent');await recent.waitFor();
  assert.equal(await recent.count(),1);
  for(const theme of ['light','dark']){
   await page.evaluate(t=>document.documentElement.dataset.theme=t,theme);
   const r=await recent.evaluate(e=>{
    const layout=e.closest('.nexdo-detail-layout'),p=layout.querySelector('.nexdo-detail-primary'),side=layout.querySelector('.nexdo-detail-side-column'),a=p.getBoundingClientRect(),b=side.getBoundingClientRect();
    return {count:e.querySelectorAll('.nexdo-recent-app').length,all:[...e.querySelectorAll('.nexdo-recent-app')].map(a=>({href:new URL(a.href).pathname,img:a.querySelector('img')?.getAttribute('src'),rating:!!a.querySelector('.nexdo-app-rating')})),right:b.left>=a.right-2,below:b.top>=a.bottom-2,related:!!p.querySelector('.detail-related,.v-related'),overflow:document.documentElement.scrollWidth>document.documentElement.clientWidth+1};
   });
   assert(r.count>=8&&r.count<=20,JSON.stringify(r));assert(r.all.every(a=>a.href!==detailLink&&a.img&&a.rating));assert.equal(new Set(r.all.map(a=>a.href)).size,r.count);
   assert(r.related&&!r.overflow,JSON.stringify(r));assert(mobile?r.below:r.right,JSON.stringify(r));
  }
 }
 await ctx.close();
}console.log('Flat rectangular directory tiles, four desktop columns, two mobile visible, ten per swipe row, footer sidebar and ratings verified');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
