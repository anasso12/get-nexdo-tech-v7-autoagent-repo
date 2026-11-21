/* GET.NEXDO shared navigation: same sections on every page; languages first on mobile. */
(()=>{'use strict';
if(window.__nexdoMobileNavReady)return;
const header=document.querySelector('.header');
const root=header?.querySelector('.nav, .v-head');
if(!header||!root)return;
window.__nexdoMobileNavReady=true;
const locale=['en','fr','ar'].includes((document.documentElement.lang||'en').toLowerCase().slice(0,2))
  ?document.documentElement.lang.toLowerCase().slice(0,2):'en';
const p=locale==='en'?'':'/'+locale;
const words={
 en:{menu:'Open navigation menu',close:'Close menu',language:'Language',explore:'Explore',categories:'All categories',pc:'PC Apps',mobile:'Mobile Apps',games:'Games',latest:'Latest PC',security:'Security',productivity:'Productivity',creative:'Creative',utilities:'Utilities',developer:'Developer',disclosure:'About & Disclosure'},
 fr:{menu:'Ouvrir le menu',close:'Fermer le menu',language:'Langue',explore:'Explorer',categories:'Toutes les catégories',pc:'Applications PC',mobile:'Applications mobiles',games:'Jeux',latest:'Nouveautés PC',security:'Sécurité',productivity:'Productivité',creative:'Création',utilities:'Utilitaires',developer:'Développement',disclosure:'À propos et mentions'},
 ar:{menu:'افتح القائمة',close:'أغلق القائمة',language:'اللغة',explore:'استكشف',categories:'جميع الأقسام',pc:'برامج الكمبيوتر',mobile:'تطبيقات الجوال',games:'الألعاب',latest:'أحدث برامج الكمبيوتر',security:'الأمان',productivity:'الإنتاجية',creative:'الإبداع',utilities:'الأدوات',developer:'البرمجة',disclosure:'حول الموقع والإفصاح'}
};
const w=words[locale];
const entries=[
 ['mobile','/mobile/'],['games','/games/'],['pc','/index.html'],['latest','/latest/'],
 ['security','/security-tools.html'],['productivity','/productivity-apps.html'],
 ['creative','/creative-software.html'],['utilities','/system-utilities.html'],
 ['developer','/developer-tools.html'],['disclosure','/disclosure.html']
];
const fullpath=(path,lang=locale)=>(lang==='en'?'':'/'+lang)+path;
const currentPath=location.pathname.replace(/^\/(?:fr|ar)(?=\/)/,'');
function currentMatches(key){
 if(key==='pc')return currentPath==='/'||currentPath==='/index.html'||currentPath.startsWith('/apps/');
 if(key==='mobile'||key==='games')return currentPath==='/'+key+'/'||currentPath.startsWith('/'+key+'/apps/');
 if(key==='latest')return currentPath.startsWith('/latest/');
 return currentPath==='/'+entries.find(x=>x[0]===key)?.[1].slice(1);
}
function link(key,path,cls=''){
 const a=document.createElement('a');
 a.href=fullpath(path);
 a.textContent=w[key];if(cls)a.className=cls;
 if(currentMatches(key))a.setAttribute('aria-current','page');
 return a;
}
// Rebuild the desktop navigation so it has the same catalog everywhere,
// including individual app pages, category pages and localized directories.
let desktop=root.querySelector('.navlinks, .v-links');
if(!desktop){
 desktop=document.createElement('nav');desktop.className='navlinks';
 desktop.setAttribute('aria-label',w.explore);
 const langSwitch=root.querySelector('.lang-switch');
 if(langSwitch)langSwitch.before(desktop);else root.append(desktop);
}
desktop.replaceChildren();
desktop.classList.add('nexdo-global-links');
for(const [key,path] of entries.slice(0,4))desktop.append(link(key,path));
const more=document.createElement('details');more.className='nexdo-desktop-more';
const moreToggle=document.createElement('summary');
moreToggle.textContent=w.categories;
more.append(moreToggle);
const morePanel=document.createElement('div');morePanel.className='nexdo-desktop-more-panel';
for(const [key,path] of entries.slice(4))morePanel.append(link(key,path));
more.append(morePanel);desktop.append(more);
desktop.setAttribute('aria-label',w.explore);
document.addEventListener('pointerdown',e=>{if(more.open&&!more.contains(e.target))more.open=false});
// Preserve each page's exact translated path when available.
// Fallback is the same relative route in the selected locale.
const langGroup=document.createElement('div');langGroup.className='site-menu-languages';
const originalLinks=header.querySelectorAll('.lang-switch a[lang]');
for(const l of ['en','fr','ar']){
 const src=[...originalLinks].find(a=>a.getAttribute('lang')===l);
 const a=document.createElement('a');a.textContent=l.toUpperCase();a.lang=l;
 a.href=src?.href||fullpath(currentPath==='/'?'/index.html':currentPath,l);
 if(l===locale)a.setAttribute('aria-current','page');
 langGroup.append(a);
}
const hamburger='<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>';
const menu=document.createElement('details');menu.className='site-mobile-menu';
const toggle=document.createElement('summary');toggle.className='site-menu-toggle';
toggle.setAttribute('aria-label',w.menu);
toggle.innerHTML=hamburger+'<span class="sr-only">'+w.menu+'</span>';
const panel=document.createElement('div');panel.className='site-menu-panel';
const first=document.createElement('section');first.className='site-menu-language-section';
const caption=document.createElement('div');caption.className='site-menu-caption';caption.textContent=w.language;
first.append(caption,langGroup);panel.append(first);
const links=document.createElement('nav');links.className='site-menu-links';links.setAttribute('aria-label',w.explore);
for(const [key,path] of entries.slice(0,4))links.append(link(key,path,'site-menu-primary site-menu-'+key));
panel.append(links);
const extras=document.createElement('section');extras.className='site-menu-extra';
const extraTitle=document.createElement('div');extraTitle.className='site-menu-caption';extraTitle.textContent=w.categories;
const extraLinks=document.createElement('div');extraLinks.className='site-menu-extra-links';
for(const [key,path] of entries.slice(4))extraLinks.append(link(key,path));
extras.append(extraTitle,extraLinks);panel.append(extras);
menu.append(toggle,panel);root.append(menu);
menu.addEventListener('toggle',()=>{
 toggle.setAttribute('aria-label',menu.open?w.close:w.menu);
 document.documentElement.classList.toggle('site-menu-open',menu.open&&window.matchMedia('(max-width: 960px)').matches);
});
document.addEventListener('pointerdown',e=>{if(menu.open&&!menu.contains(e.target))menu.open=false});
document.addEventListener('keydown',e=>{if(e.key==='Escape'){
 if(menu.open){menu.open=false;toggle.focus()}
 if(more.open)more.open=false;
}});
menu.addEventListener('click',e=>{if(e.target.closest('a'))menu.open=false});
window.addEventListener('resize',()=>{if(innerWidth>960)menu.open=false},{passive:true});
})();
