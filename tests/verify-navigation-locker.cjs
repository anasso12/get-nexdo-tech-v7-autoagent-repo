/* Integration checks for separate sponsored links and official catalog routing. */
'use strict';
const fs=require('node:fs');
const assert=require('node:assert/strict');
const {JSDOM,VirtualConsole}=require('jsdom');
const navJS=fs.readFileSync('site/assets/mobile-nav.js','utf8');
const gateJS=fs.readFileSync('site/assets/download-gate.js','utf8');
const KEY='get.nexdo.download.v1';
const errors=[];
function page(file,url){
 const virtualConsole=new VirtualConsole();
 virtualConsole.on('jsdomError',err=>{
  if(String(err.message).includes('Not implemented: navigation'))return;
  errors.push(file+' '+err.message);
 });
 return new JSDOM(fs.readFileSync(file,'utf8'),{
  url:'https://nexdo.tech'+url,runScripts:'outside-only',virtualConsole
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
 assert.equal(d.querySelectorAll('.site-menu-links a').length,3,file+' primary sections');
 assert.equal(d.querySelectorAll('.site-category-dropdown .site-menu-extra-links a').length,10,file+' category links');
 assert.equal(d.querySelectorAll('.site-menu-footer a').length,2,file+' footer/legal link');
 assert.equal(d.querySelectorAll('.nexdo-global-links > a').length,4,file+' desktop primary');
 assert.equal(d.querySelectorAll('.nexdo-desktop-more-panel .nexdo-mega-column a').length,11,file+' desktop categories');
 assert(d.querySelector('.site-menu-links a[href$="/mobile/"]'),file+' missing Mobile');
 assert(d.querySelector('.site-menu-links a[href$="/games/"]'),file+' missing Games');
 const home=/^\/(fr|ar)\//.exec(url)?.[1];
 const expected=[...(home?['/'+home]:[''])];
 const homePath=expected[0]+'/';
 assert.equal(new URL(d.querySelector('header a.brand').href).pathname,homePath,file+' wrong home logo');
 for(const menu of ['.site-menu-links','.nexdo-global-links'])assert.deepEqual([...d.querySelectorAll(menu+' > a')].map(a=>new URL(a.href).pathname),['mobile/','games/','latest/',...(menu==='.nexdo-global-links'?['blog/']:[])].map(p=>homePath+p),file+' wrong primary navigation');
 assert.equal(new URL(d.querySelector('.site-menu-footer a:last-child').href).pathname,homePath+'blog/',file+' missing final Blog link');
 assert.equal(d.querySelectorAll('.nexdo-desktop-more-panel .nexdo-mega-card img[data-menu-art="dark"]').length,3,file+' illustrated categories');
 assert.equal(d.querySelectorAll('.nexdo-desktop-more-panel .nexdo-mega-column').length,2,file+' text columns');
 for(const kind of ['wordpress-plugins','ai-tools','mcp','browser-extensions','tv-apps'])for(const menu of ['.site-category-dropdown','.nexdo-desktop-more-panel'])assert(d.querySelector(menu+' a[href$="/'+kind+'/"]'),file+' missing '+kind+' in '+menu);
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
 assert(rails.reduce((n,el)=>n+el.querySelectorAll('.flip-card').length,0)>=120,file+' missing catalog items');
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
function catalogRoute(file,url,selector){
 const dom=page(file,url);
 const w=dom.window;
 let popupCount=0;
 w.open=()=>{popupCount++;return null};
 w.eval(gateJS);
 const el=w.document.querySelector(selector);
 assert(el,file+' missing catalog action '+selector);
 const card=el.closest('.flip-card,.v-card');
 assert(card,file+' action not in catalog card');
 const detail=card.querySelector('.app-detail-link[href],.v-card-intro h2 a[href],h2 a[href]');
 assert(detail&&/^\/(?:fr\/|ar\/)?(?:apps|mobile\/apps|games\/apps)\//.test(new URL(detail.href).pathname),file+' missing same-site detail destination');
 const click=new w.MouseEvent('click',{bubbles:true,cancelable:true,button:0});
 el.dispatchEvent(click);
 assert(click.defaultPrevented,file+' must route catalog download internally');
 assert.equal(popupCount,0,file+' must never open locker from catalog');
 assert.equal(w.sessionStorage.getItem(KEY),null,file+' must never store download context from catalog');
 w.close();
}
catalogRoute('site/index.html','/index.html','.flip-card .unlock-action');
catalogRoute('site/fr/index.html','/fr/index.html','.flip-card .unlock-action');
catalogRoute('site/mobile/index.html','/mobile/','.v-card .v-btn');
catalogRoute('site/fr/mobile/index.html','/fr/mobile/','.v-card .v-btn');
catalogRoute('site/games/index.html','/games/','.v-card .v-btn');
function detailLink(file,url,selector){
 const dom=page(file,url),w=dom.window;
 let opened=null;
 w.open=route=>{opened=route;return {opener:{}}};
 w.eval(gateJS);
 const btn=w.document.querySelector(selector);
 assert(btn,file+' missing official action '+selector);
 const click=new w.MouseEvent('click',{bubbles:true,cancelable:true,button:0});
 btn.dispatchEvent(click);
 assert(!click.defaultPrevented,file+' official action must use native link');
 assert.equal(opened,null,file+' official action must never open Smart Link');
 const banners=w.document.querySelectorAll('[data-nexdo-sponsored]');assert.equal(banners.length,1,file+' must have one sponsored banner');assert(banners[0].previousElementSibling.matches('.detail-hero,.v-detail'),file+' sponsored banner must be below full detail hero');const offer=banners[0].querySelector('a');assert.equal(offer.href,'https://hub.hoprly.com/s?p=o0J6y2e3W0TU7Js');assert.equal(offer.target,'_blank');assert(offer.rel.includes('sponsored'));
 assert.equal(w.sessionStorage.getItem(KEY),null,file+' should not create any locker context');
 assert(btn.href.startsWith('https://'),file+' original official download must stay available');
 w.close();
 return btn.href;
}
function detailCTA(file,url,platform){
 return detailLink(file,url,'.nexdo-platform-grid a.nexdo-platform-download[data-platform="'+platform+'"]');
}
{
 const dom=page('site/apps/textream/index.html','/apps/textream/'),w=dom.window;
 let popups=0;w.open=()=>{popups++;return null};w.eval(gateJS);
 const a=w.document.querySelector('.detail-aside[data-nexdo-source-card] a[href]');
 assert(a,'missing source link');
 const click=new w.MouseEvent('click',{bubbles:true,cancelable:true,button:0});a.dispatchEvent(click);
 assert(!click.defaultPrevented,'ordinary source link intercepted');assert.equal(popups,0);
 const internal=w.document.createElement('a');internal.href='/mobile/';internal.target='_blank';w.document.body.append(internal);
 internal.addEventListener('click',e=>e.preventDefault());internal.dispatchEvent(new w.MouseEvent('click',{bubbles:true,cancelable:true,button:0}));
 assert(!internal.hasAttribute('target'),'internal links must stay in same tab');assert.equal(popups,0);w.close();
}
detailLink('site/apps/textream/index.html','/apps/textream/','.nexdo-platform-grid a[data-platform="github"]');
detailCTA('site/mobile/apps/microsoft-copilot-541164041/index.html','/mobile/apps/microsoft-copilot-541164041/','website');
detailCTA('site/apps/blender/index.html','/apps/blender/','windows');
detailCTA('site/fr/apps/blender/index.html','/fr/apps/blender/','linux');
detailCTA('site/mobile/apps/whatsapp-310633997/index.html','/mobile/apps/whatsapp-310633997/','ios');
detailCTA('site/mobile/apps/whatsapp-310633997/index.html','/mobile/apps/whatsapp-310633997/','android');
detailCTA('site/games/apps/candywrapper-harmonyhoney/index.html','/games/apps/candywrapper-harmonyhoney/','browser');
assert(!gateJS.includes("locker.html?app="),'old Locker route still active in download gateway');
assert(!gateJS.includes('sessionStorage.setItem'),'Smart Link gateway must not require locker session');
assert.deepEqual(errors,[],'Unexpected DOM errors');
console.log('PASS: catalog CTAs open app detail only; official app-detail actions are independent of optional sponsored offer links.');