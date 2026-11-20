/* GET.NEXDO unified responsive header: shared by PC, Mobile and Games. */
(()=>{'use strict';
if(window.__nexdoMobileNavReady)return;
window.__nexdoMobileNavReady=true;
const header=document.querySelector('.header');
const root=header?.querySelector('.nav, .v-head');
if(!header||!root)return;
const lang=(document.documentElement.lang||'en').toLowerCase().slice(0,2);
const locale=['fr','ar'].includes(lang)?lang:'en';
const prefixes={en:'',fr:'/fr',ar:'/ar'};
const pathFor=(suffix)=>prefixes[locale]+'/'+suffix;
const strings={
 en:{menu:'Open navigation menu',close:'Close menu',language:'Language',explore:'Explore',mobile:'Mobile Apps',games:'Games',pc:'PC Apps',latest:'Latest PC',categories:'More categories'},
 fr:{menu:'Ouvrir le menu',close:'Fermer le menu',language:'Langue',explore:'Explorer',mobile:'Applications mobiles',games:'Jeux',pc:'Applications PC',latest:'Nouveautés PC',categories:'Autres catégories'},
 ar:{menu:'افتح القائمة',close:'أغلق القائمة',language:'اللغة',explore:'استكشف',mobile:'تطبيقات الجوال',games:'الألعاب',pc:'برامج الكمبيوتر',latest:'أحدث برامج الكمبيوتر',categories:'أقسام أخرى'}
};
const w=strings[locale];
const phone='<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="6.5" y="2" width="11" height="20" rx="2.2"/><path d="M10 5h4M11 18.5h2"/></svg>';
const hamburger='<svg viewBox="0 0 24 24" width="21" height="21" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>';
const normalize=(a)=>{const l=a.getAttribute('lang');if(l&&['en','fr','ar'].includes(l)){a.textContent=l.toUpperCase();if(l===locale)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');}};
header.querySelectorAll('.lang-switch a[lang]').forEach(normalize);
const nav=root.querySelector('.navlinks, .v-links');
if(nav){
 const existing=nav.querySelector('a[href*="/mobile/"]');
 if(existing){
   if(!existing.querySelector('svg'))existing.insertAdjacentHTML('afterbegin',phone);
   existing.classList.add('nav-mobile-entry');
 }else{
   const a=document.createElement('a');a.href=pathFor('mobile/');a.className='nav-mobile-entry';
   a.innerHTML=phone+'<span>'+w.mobile+'</span>';
   nav.appendChild(a);
 }
}
const shortcut=document.createElement('a');shortcut.className='site-mobile-shortcut';shortcut.href=pathFor('mobile/');
shortcut.innerHTML=phone+'<span>'+w.mobile+'</span>';
shortcut.setAttribute('aria-label',w.mobile);
if(location.pathname===pathFor('mobile/')||location.pathname.startsWith(pathFor('mobile/apps/')))shortcut.setAttribute('aria-current','page');
const langGroup=document.createElement('div');langGroup.className='site-menu-languages';
for(const l of ['en','fr','ar']){
 const src=header.querySelector('.lang-switch a[lang="'+l+'"]');
 const a=document.createElement('a');a.textContent=l.toUpperCase();a.lang=l;
 const currentPath=location.pathname.replace(/^\/(fr|ar)(?=\/)/,'');
 a.href=src?.getAttribute('href')||((l==='en'?'':'/'+l)+(currentPath==='/'?'/index.html':currentPath));
 if(l===locale)a.setAttribute('aria-current','page');
 langGroup.append(a);
}
const menu=document.createElement('details');menu.className='site-mobile-menu';
const toggle=document.createElement('summary');toggle.className='site-menu-toggle';toggle.innerHTML=hamburger+'<span class="sr-only">'+w.menu+'</span>';
toggle.setAttribute('aria-label',w.menu);toggle.setAttribute('aria-haspopup','true');
const panel=document.createElement('div');panel.className='site-menu-panel';
const langSection=document.createElement('section');langSection.className='site-menu-section site-menu-language-section';
const langLabel=document.createElement('div');langLabel.className='site-menu-caption';langLabel.textContent=w.language;
langSection.append(langLabel,langGroup);panel.append(langSection);
const main=document.createElement('nav');main.className='site-menu-links';main.setAttribute('aria-label',w.explore);
const important=[
 [w.pc,pathFor('index.html'),'desktop'],
 [w.mobile,pathFor('mobile/'),'mobile'],
 [w.games,pathFor('games/'),'games'],
 [w.latest,pathFor('latest/'),'latest']
];
const seen=new Set();
function addLink(text,href,extra){
 if(!href)return;
 const url=new URL(href,location.href);if(url.origin!==location.origin)return;
 const key=url.pathname.replace(/index\.html$/,'').replace(/\/$/,'').toLowerCase();
 if(seen.has(key))return;seen.add(key);
 const a=document.createElement('a');a.href=url.pathname+url.search+url.hash;
 a.textContent=text.trim();if(extra)a.className=extra;
 const active=location.pathname.replace(/index\.html$/,'').replace(/\/$/,'').toLowerCase()===key;
 if(active)a.setAttribute('aria-current','page');
 main.append(a);
}
important.forEach(([label,url,cls])=>addLink(label,url,'site-menu-primary site-menu-'+cls));
const extras=document.createElement('div');extras.className='site-menu-extra';
const extraLabel=document.createElement('div');extraLabel.className='site-menu-caption';extraLabel.textContent=w.categories;
extras.append(extraLabel);
const extraLinks=document.createElement('div');extraLinks.className='site-menu-extra-links';
if(nav)for(const a of nav.querySelectorAll('a[href]')){
 const href=a.getAttribute('href'),label=(a.textContent||'').trim();
 if(!label||!href||a.classList.contains('nav-cta'))continue;
 const url=new URL(href,location.href);if(url.origin!==location.origin)continue;
 const key=url.pathname.replace(/index\.html$/,'').replace(/\/$/,'').toLowerCase();
 if(seen.has(key))continue;
 const clone=document.createElement('a');clone.href=url.pathname+url.search+url.hash;clone.textContent=label;
 extraLinks.append(clone);seen.add(key);
}
panel.append(main);
if(extraLinks.children.length){extras.append(extraLinks);panel.append(extras)}
menu.append(toggle,panel);
root.append(shortcut,menu);
toggle.addEventListener('click',()=>{toggle.setAttribute('aria-label',menu.open?w.menu:w.close)});
menu.addEventListener('toggle',()=>{
 const opened=menu.open;
 toggle.setAttribute('aria-label',opened?w.close:w.menu);
 document.documentElement.classList.toggle('site-menu-open',opened&&window.matchMedia('(max-width: 960px)').matches);
});
document.addEventListener('pointerdown',e=>{if(menu.open&&!menu.contains(e.target))menu.open=false});
document.addEventListener('keydown',e=>{
 if(e.key==='Escape'&&menu.open){menu.open=false;toggle.focus()}
});
menu.addEventListener('click',e=>{if(e.target.closest('a'))menu.open=false});
window.addEventListener('resize',()=>{if(window.innerWidth>960)menu.open=false},{passive:true});
})();
