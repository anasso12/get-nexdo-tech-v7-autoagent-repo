const {chromium}=require('playwright');const assert=require('node:assert/strict');
function lum(rgb){const c=rgb.match(/\d+/g).slice(0,3).map(Number).map(x=>{x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4});return c[0]*.2126+c[1]*.7152+c[2]*.0722}
function ratio(a,b){const x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)}
(async()=>{const browser=await chromium.launch();try{
 for(const width of [320,390,1366])for(const locale of ['','fr/','ar/']){
 const context=await browser.newContext({viewport:{width,height:850},reducedMotion:'reduce'});const page=await context.newPage();await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
 await page.goto('http://127.0.0.1:8765/'+locale);await page.locator('.header .nexdo-theme-toggle').waitFor();
 await page.evaluate(()=>localStorage.setItem('nexdo-cookie-consent-v1','reject'));await page.reload();
 await page.locator('.header .nexdo-theme-toggle').waitFor();
 for(const theme of ['dark','light']){
 await page.evaluate(t=>document.documentElement.dataset.theme=t,theme);
 for(const y of [0,400]){
 await page.evaluate(y=>window.scrollTo(0,y),y);await page.waitForTimeout(80);
 const d=await page.locator('.header').evaluate(h=>({bg:getComputedStyle(h).backgroundColor,position:getComputedStyle(h).position,top:h.getBoundingClientRect().top,height:h.getBoundingClientRect().height,topbar:h.previousElementSibling?.matches('.nexdo-social-topbar')?h.previousElementSibling.getBoundingClientRect().bottom:null,topbarTop:h.previousElementSibling?.getBoundingClientRect().top,topbarPosition:getComputedStyle(h.previousElementSibling).position,announce:h.nextElementSibling?.matches('.announce'),messages:h.previousElementSibling?.querySelectorAll('.nexdo-topbar-message').length,social:h.previousElementSibling?.querySelectorAll('.nexdo-social-icon').length,oldPause:h.previousElementSibling?.querySelectorAll('.nexdo-topbar-pause').length,hosts:[...h.previousElementSibling.querySelectorAll('.nexdo-social-icon')].map(a=>new URL(a.href).hostname),urls:[...h.previousElementSibling.querySelectorAll('.nexdo-social-icon')].map(a=>a.href),barWidth:h.previousElementSibling.scrollWidth,viewport:document.documentElement.clientWidth,colors:[...h.querySelectorAll('.brand,.brand-word,.brand-hot,.brand small,.nexdo-global-links>a,.nexdo-desktop-more>summary,.site-language-toggle,.site-menu-toggle,.nexdo-theme-toggle')].filter(e=>e.getClientRects().length&&e.getBoundingClientRect().width>0).map(e=>({label:e.className,color:getComputedStyle(e).color})),logo:getComputedStyle(h.querySelector('.brand'),'::before').color}));
 assert.equal(d.bg,theme==='dark'?'rgb(232, 184, 78)':'rgb(18, 84, 206)');assert.equal(d.position,'sticky');assert.equal(d.height,width<=960?54:58);assert(d.announce,'Original announcement must follow header');assert(d.topbar!==null,'Social top bar must precede header');assert.equal(d.messages,3);assert.equal(d.social,5);assert.equal(d.oldPause,0);assert.deepEqual(d.hosts,['www.facebook.com','twitter.com','www.reddit.com','discord.gg','t.me']);assert.equal(d.urls[0],'https://www.facebook.com/get.nexdo.tech');assert.equal(d.urls[2],'https://www.reddit.com/u/BEONTooP/s/MdBTsjJun6');assert.equal(d.urls[3],'https://discord.gg/2h7UcT7e7');assert(d.barWidth<=d.viewport+1,JSON.stringify(d));assert.equal(d.topbarPosition,'sticky');assert(Math.abs(d.topbarTop)<2,JSON.stringify(d));assert(Math.abs(d.top-d.topbar)<2,JSON.stringify(d));
 for(const c of d.colors)assert(ratio(c.color,d.bg)>=4.5,JSON.stringify({theme,c,bg:d.bg}));assert(ratio(d.logo,d.bg)>=4.5);
 }
 }
 await context.close();
 }console.log('Gold/blue sticky header and accessible foreground contrast verified');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
