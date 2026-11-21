/* Integration checks for GET.NEXDO shared navigation & optional locker. */
'use strict';
const fs=require('node:fs');
const assert=require('node:assert/strict');
const {JSDOM,VirtualConsole}=require('jsdom');
const navJS=fs.readFileSync('site/assets/mobile-nav.js','utf8');
const gateJS=fs.readFileSync('site/assets/download-gate.js','utf8');
const lockerJS=fs.readFileSync('site/assets/locker-continue.js','utf8');
const KEY='get.nexdo.download.v1';
const errors=[];
function page(file,url){
 const virtualConsole=new VirtualConsole();
 virtualConsole.on('jsdomError',err=>{
  if(String(err.message).includes('Not implemented: navigation'))return;
  errors.push(file+' '+err.message);
 });
 return new JSDOM(fs.readFileSync(file,'utf8'),{
  url:'https://get.nexdo.tech'+url,runScripts:'outside-only',virtualConsole
 });
}
const navCases=[
 ['site/index.html','/index.html'],['site/fr/index.html','/fr/index.html'],
 ['site/ar/security-tools.html','/ar/security-tools.html'],
 ['site/apps/pake/index.html','/apps/pake/'],
 ['site/fr/apps/pake/index.html','/fr/apps/pake/'],
 ['site/mobile/index.html','/mobile/'],
 ['site/ar/mobile/index.html','/ar/mobile/'],
 ['site/games/index.html','/games/'],
 ['site/fr/games/index.html','/fr/games/'],
 ['site/mobile/apps/wechat-414478124/index.html','/mobile/apps/wechat-414478124/'],
 ['site/games/apps/dream-arcade-demo-ritrls/index.html','/games/apps/dream-arcade-demo-ritrls/'],
 ['site/locker.html','/locker.html'],['site/fr/locker.html','/fr/locker.html'],
 ['site/ar/locker.html','/ar/locker.html']
];
for(const [file,url] of navCases){
 const dom=page(file,url);
 dom.window.eval(navJS);
 const d=dom.window.document;
 assert(d.querySelector('.site-lang-dropdown'),file+' missing header language dropdown');
 assert(d.querySelector('.site-category-dropdown'),file+' missing category accordion');
 assert.equal(d.querySelector('.site-menu-panel .site-lang-options'),null,file+' language switch must be outside menu');
 assert.deepEqual([...d.querySelectorAll('.site-lang-dropdown .site-lang-options a')].map(a=>a.lang),['en','fr','ar'],file);
 assert.equal(d.querySelectorAll('.site-menu-links a').length,4,file+' primary sections');
 assert.equal(d.querySelectorAll('.site-category-dropdown .site-menu-extra-links a').length,5,file+' category links');
 assert.equal(d.querySelectorAll('.site-menu-footer a').length,1,file+' footer/legal link');
 assert.equal(d.querySelectorAll('.nexdo-global-links > a').length,4,file+' desktop primary');
 assert.equal(d.querySelectorAll('.nexdo-desktop-more-panel a').length,6,file+' desktop categories');
 assert(d.querySelector('.site-menu-links a[href$="/mobile/"]'),file+' missing Mobile');
 assert(d.querySelector('.site-menu-links a[href$="/games/"]'),file+' missing Games');
 assert(d.querySelector('.site-category-dropdown a[href$="/developer-tools.html"]'),file+' missing Developer');
 assert(d.querySelector('.site-category-dropdown a[href$="/productivity-apps.html"]'),file+' missing Productivity');
 dom.window.close();
}
// Home pages are no longer an endless flat grid: five independent carousels.
const homeJS=fs.readFileSync('site/assets/site.js','utf8');
for(const [file,route] of [['site/index.html','/index.html'],['site/fr/index.html','/fr/index.html'],['site/ar/index.html','/ar/index.html']]){
 const dom=page(file,route);
 const w=dom.window;
 w.matchMedia=()=>({matches:false,addEventListener(){},removeEventListener(){}});
 w.eval(homeJS);
 const d=w.document;
 const rails=[...d.querySelectorAll('#toolsGrid .home-category-row')];
 assert.equal(rails.length,5,file+' missing five category carousels');
 assert.equal(rails.reduce((n,el)=>n+el.querySelectorAll('.flip-card').length,0),120,file+' missing catalog items');
 assert.equal(d.querySelectorAll('#toolsGrid .home-category-track').length,5,file);
 assert.equal(d.querySelectorAll('#toolsGrid .home-slider-arrow').length,10,file+' missing previous/next controls');
 assert(rails.every(el=>el.querySelector('h3')&&el.querySelector('.home-category-view')),file+' heading or browse category link missing');
 const query=d.querySelector('#searchInput');
 query.value='steamtools';
 query.dispatchEvent(new w.Event('input',{bubbles:true}));
 assert(d.querySelectorAll('#toolsGrid .home-category-row').length>=1,file+' search removed all relevant rows');
 query.value='';
 query.dispatchEvent(new w.Event('input',{bubbles:true}));
 assert.equal(d.querySelectorAll('#toolsGrid .home-category-row').length,5,file+' search restoration failed');
 w.close();
}
const css=fs.readFileSync('site/assets/site.css','utf8');
assert(css.includes('grid-auto-columns:calc((100% - 48px)/4)'), 'Desktop 4-card width missing');
assert(css.includes('grid-auto-columns:calc((100% - 10px)/2)'), 'Mobile 2-card width missing');
function cta(file,url,selector,expectedKind,popupAllowed=false){
 const dom=page(file,url);
 let launched=null;
 let clonedContext=null;
 dom.window.open=(route)=>{
  launched=route;
  if(!popupAllowed)return null;
  return {opener:{},sessionStorage:{setItem:(k,v)=>{if(k===KEY)clonedContext=JSON.parse(v)}}};
 };
 dom.window.eval(gateJS);
 const d=dom.window.document;
 const button=d.querySelector(selector);
 assert(button,file+' missing CTA selector '+selector);
 const evt=new dom.window.MouseEvent('click',{bubbles:true,cancelable:true,button:0});
 button.dispatchEvent(evt);
 assert(evt.defaultPrevented,file+' failed to intercept CTA');
 const ctx=JSON.parse(dom.window.sessionStorage.getItem(KEY)||'null');
 assert(ctx&&ctx.url.startsWith('https://'),file+' context not stored');
 assert.equal(ctx.kind,expectedKind,file+' wrong type');
 assert(launched&&launched.includes('locker.html?app='),file+' never opened optional locker');
 if(popupAllowed)assert(clonedContext&&clonedContext.url===ctx.url&&clonedContext.popupMode===true,file+' popup lost official context');
 dom.window.close();
 return ctx;
}
const pc=cta('site/index.html','/index.html','.flip-card .unlock-action','pc',true);
const pcDetail=cta('site/apps/pake/index.html','/apps/pake/','.detail-buttons [data-download]','pc');
cta('site/fr/apps/pake/index.html','/fr/apps/pake/','.detail-buttons .back-link','pc');
cta('site/apps/notion/index.html','/apps/notion/','.detail-content a.detail-secondary:not(.back-link)','pc');
const mobile=cta('site/mobile/index.html','/mobile/','.v-card .v-btn','mobile',true);
cta('site/fr/mobile/index.html','/fr/mobile/','.v-card .v-btn','mobile');
cta('site/mobile/apps/wechat-414478124/index.html','/mobile/apps/wechat-414478124/','.v-detail .v-primary','mobile');
const games=cta('site/games/index.html','/games/','.v-card .v-btn','game');
const browserGame=cta('site/games/apps/dream-arcade-demo-ritrls/index.html','/games/apps/dream-arcade-demo-ritrls/','.v-detail .v-primary','game');
assert(browserGame.url.includes('github.io'));
for(const [loc,context] of [['en',pc],['fr',mobile],['ar',browserGame]]){
 const prefix=loc==='en'?'':loc+'/';
 const path='site/'+prefix+'locker.html';
 assert(!fs.readFileSync(path,'utf8').includes('locker-view-offer'),loc+' must not have two CTAs');
 for(const popupMode of [true,false]){
  const dom=page(path,'/'+prefix+'locker.html');
  const w=dom.window;
  w.sessionStorage.setItem(KEY,JSON.stringify({...context,popupMode}));
  let launched=0;
  w._CJ=()=>{launched++};
  w.eval(lockerJS);
  w.dispatchEvent(new w.Event('load'));
  const next=w.document.getElementById('official-continue');
  assert.equal(next.hidden,popupMode,'Wrong CTA visibility on '+loc+' mode '+popupMode);
  if(!popupMode)assert.equal(next.href,context.url,'Fallback official URL incorrect on '+loc);
  assert.equal(w.document.querySelectorAll('.locker-actions a:not([hidden]), .locker-actions button:not([hidden])').length,
    popupMode?0:1,'Locker must show zero popup CTAs or one fallback CTA on '+loc);
  assert.equal(launched,1,'Optional provider should auto-start on '+loc);
  dom.window.close();
 }
}
const noSelection=page('site/locker.html','/locker.html');
noSelection.window.eval(lockerJS);
assert(noSelection.window.document.getElementById('official-continue').hidden,'Missing selection must never redirect');
noSelection.window.close();
assert.deepEqual(errors,[],'Unexpected DOM errors');
console.log('PASS: 14 localized navigation routes, single download CTA, automatic optional locker in new tab, official same-tab link and one-button blocked-popup fallback.');
