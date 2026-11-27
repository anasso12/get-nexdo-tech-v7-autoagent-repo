/* NEXDO V13 — shared premium header and compact responsive dropdowns. */
(()=>{'use strict';
if(window.__nexdoMobileNavReady)return;
const header=document.querySelector('.header');
const root=header?.querySelector('.nav,.v-head');
if(!header||!root)return;
window.__nexdoMobileNavReady=true;
/* V44: keep the original announcement below navigation. */
const announcement=header.parentElement?.querySelector(':scope > .announce');
if(announcement&&header.nextElementSibling!==announcement)header.after(announcement);
const topbar=header.previousElementSibling?.matches('.nexdo-social-topbar')?header.previousElementSibling:null;
/* V45: measure the sticky social strip so the header never overlaps it. */
if(topbar){
 const syncTopbarHeight=()=>document.documentElement.style.setProperty('--nexdo-sticky-topbar-height',topbar.getBoundingClientRect().height+'px');
 syncTopbarHeight();
 if('ResizeObserver' in window){const resizeObserver=new ResizeObserver(syncTopbarHeight);resizeObserver.observe(topbar)}
 window.addEventListener('resize',syncTopbarHeight,{passive:true});
 document.fonts?.ready.then(syncTopbarHeight);
}
const pause=topbar?.querySelector('.nexdo-topbar-ticker');
if(pause){
 const l=document.documentElement.lang.slice(0,2);
 const labels=({en:['Pause announcements','Resume announcements'],fr:['Mettre les annonces en pause','Reprendre les annonces'],ar:['إيقاف حركة الإعلانات','استئناف حركة الإعلانات']})[l]||['Pause announcements','Resume announcements'];
 pause.addEventListener('click',()=>{const stopped=topbar.classList.toggle('is-paused');pause.setAttribute('aria-pressed',String(stopped));pause.setAttribute('aria-label',labels[stopped?1:0])});
}

const syncHeader=()=>header.classList.toggle('nexdo-header-scrolled',window.scrollY>8);
window.addEventListener('scroll',syncHeader,{passive:true});syncHeader();
const locale=['fr','ar'].includes((document.documentElement.lang||'en').slice(0,2))?document.documentElement.lang.slice(0,2):'en';
const words={
 en:{menu:'Menu',close:'Close menu',language:'Language',explore:'Explore NEXDO',categories:'Categories',pc:'PC Apps',mobile:'Mobile Apps',games:'Games',latest:'Latest PC',security:'Security',productivity:'Productivity',creative:'Creative',utilities:'Utilities',developer:'Developer',disclosure:'About & Disclosure',browse:'Browse software and tools'},
 fr:{menu:'Menu',close:'Fermer le menu',language:'Langue',explore:'Explorer NEXDO',categories:'Catégories',pc:'Applications PC',mobile:'Applications mobiles',games:'Jeux',latest:'Nouveautés PC',security:'Sécurité',productivity:'Productivité',creative:'Création',utilities:'Utilitaires',developer:'Développement',disclosure:'À propos et mentions',browse:'Parcourir les logiciels'},
 ar:{menu:'القائمة',close:'إغلاق القائمة',language:'اللغة',explore:'استكشف NEXDO',categories:'الأقسام',pc:'برامج الكمبيوتر',mobile:'تطبيقات الجوال',games:'الألعاب',latest:'أحدث برامج الكمبيوتر',security:'الأمان',productivity:'الإنتاجية',creative:'الإبداع',utilities:'الأدوات',developer:'البرمجة',disclosure:'حول الموقع والإفصاح',browse:'تصفح البرامج والأدوات'}
};
const w=words[locale];w.blog=({en:'Blog',fr:'Blog',ar:'المدونة'})[locale];
const primary=[['mobile','/mobile/'],['games','/games/'],['latest','/latest/']];
Object.assign(w,({en:{"wordpress-plugins":"WordPress Plugins","ai-tools":"AI Tools","mcp":"MCP Servers","browser-extensions":"Browser Extensions","tv-apps":"TV Apps"},fr:{"wordpress-plugins":"Extensions WordPress","ai-tools":"Outils IA","mcp":"Serveurs MCP","browser-extensions":"Extensions navigateur","tv-apps":"Applications TV"},ar:{"wordpress-plugins":"إضافات ووردبريس","ai-tools":"أدوات الذكاء الاصطناعي","mcp":"خوادم MCP","browser-extensions":"إضافات المتصفح","tv-apps":"تطبيقات التلفاز"}})[locale]);
const categories=[['security','/security-tools.html'],['productivity','/productivity-apps.html'],['creative','/creative-software.html'],['utilities','/system-utilities.html'],['developer','/developer-tools.html'],['wordpress-plugins','/wordpress-plugins/'],['ai-tools','/ai-tools/'],['mcp','/mcp/'],['browser-extensions','/browser-extensions/'],['tv-apps','/tv-apps/']];
const extra=['disclosure','/disclosure.html'];
const prefix=l=>l==='en'?'':'/'+l;
const full=(path,l=locale)=>prefix(l)+path;
// The brand is the sole primary home link, in the current language.
const brand=root.querySelector('a.brand');if(brand)brand.href=full('/');
const current=location.pathname.replace(/^\/(?:fr|ar)(?=\/)/,'');
function active(key){
 if(key==='mobile'||key==='games')return current==='/'+key+'/'||current.startsWith('/'+key+'/apps/');
 if(key==='blog')return current==='/blog/'||current.startsWith('/blog/');
 if(key==='latest')return current.startsWith('/latest/');
 const match=[...categories,extra].find(e=>e[0]===key);
 return !!match&&(current===match[1]||(match[1].endsWith('/')&&current.startsWith(match[1]+'apps/')));
}
function item(key,path,cls=''){
 const a=document.createElement('a');a.href=full(path);a.textContent=w[key];if(cls)a.className=cls;
 if(active(key))a.setAttribute('aria-current','page');
 return a;
}
const globe='<svg aria-hidden="true" viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c-5 4.8-5 13.2 0 18M12 3c5 4.8 5 13.2 0 18"/></svg>';
const burger='<svg aria-hidden="true" viewBox="0 0 24 24" width="23" height="23" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>';
const chevron='<svg aria-hidden="true" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>';
const originalLinks=[...header.querySelectorAll('.lang-switch a[lang]')];
function langs(){
 const holder=document.createElement('div');holder.className='site-lang-options';holder.setAttribute('role','group');holder.setAttribute('aria-label',w.language);
 for(const l of ['en','fr','ar']){
  const src=originalLinks.find(a=>a.lang===l);
  const a=document.createElement('a');a.lang=l;a.setAttribute('aria-label',({en:'English',fr:'Français',ar:'العربية'})[l]);
  const flag=document.createElement('span');flag.className='nexdo-lang-flag';flag.setAttribute('aria-hidden','true');
  const flags={en:'<svg viewBox="0 0 30 20" xmlns="http://www.w3.org/2000/svg"><path fill="#21468b" d="M0 0h30v20H0z"/><path stroke="#fff" stroke-width="4" d="m0 0 30 20M30 0 0 20"/><path stroke="#c8102e" stroke-width="1.7" d="m0 0 30 20M30 0 0 20"/><path stroke="#fff" stroke-width="7" d="M15 0v20M0 10h30"/><path stroke="#c8102e" stroke-width="4" d="M15 0v20M0 10h30"/></svg>',fr:'<svg viewBox="0 0 30 20" xmlns="http://www.w3.org/2000/svg"><path fill="#0055a4" d="M0 0h10v20H0z"/><path fill="#fff" d="M10 0h10v20H10z"/><path fill="#ef4135" d="M20 0h10v20H20z"/></svg>',ar:'<svg viewBox="0 0 30 20" xmlns="http://www.w3.org/2000/svg"><path fill="#c1272d" d="M0 0h30v20H0z"/><path fill="none" stroke="#006233" stroke-width="1" d="m15 5 3 9-8-5.5h10L12 14Z"/></svg>'};
  flag.innerHTML=flags[l];const label=document.createElement('span');label.className='nexdo-lang-code';label.textContent=l.toUpperCase();a.append(flag,label);
  a.href=src?.href||full(current==='/'?'/index.html':current,l);
  if(l===locale)a.setAttribute('aria-current','page');
  holder.append(a);
 }
 return holder;
}
// Desktop remains a single compact header with an overflow categories menu.
let desktop=root.querySelector('.navlinks,.v-links');
if(!desktop){desktop=document.createElement('nav');desktop.className='navlinks';
 const langbar=root.querySelector('.lang-switch');
 if(langbar)langbar.before(desktop);else root.append(desktop);
}
desktop.replaceChildren();desktop.classList.add('nexdo-global-links');desktop.setAttribute('aria-label',w.explore);
for(const [key,path] of primary)desktop.append(item(key,path));
const more=document.createElement('details');more.className='nexdo-desktop-more';
const summary=document.createElement('summary');summary.textContent=w.categories;more.append(summary);
const morePanel=document.createElement('div');morePanel.className='nexdo-desktop-more-panel';
const featured=[['mobile','/mobile/','mobile'],['games','/games/','games'],['pc','/latest/','pc']];
const featureDescriptions=({en:['Discover mobile apps','Find your next game','Explore desktop software'],fr:['Découvrez les applications mobiles','Trouvez votre prochain jeu','Explorez les logiciels PC'],ar:['اكتشف تطبيقات الهاتف','اكتشف لعبتك القادمة','استكشف برامج الكمبيوتر']})[locale];
function featureCards(){
 const group=document.createElement('div');group.className='nexdo-mega-featured';
 featured.forEach(([key,path,img],i)=>{
  const a=item(key,path,'nexdo-mega-card');a.textContent='';
  const image=document.createElement('img');image.src='/assets/menu-'+img+'.svg';image.alt='';image.width=240;image.height=144;image.decoding='async';
  const title=document.createElement('strong');title.textContent=w[key];
  const desc=document.createElement('span');desc.textContent=featureDescriptions[i];
  image.dataset.menuArt='dark';const light=image.cloneNode();light.src='/assets/menu-'+img+'-light.svg';light.dataset.menuArt='light';a.append(image,light,title,desc);group.append(a);
 });
 return group;
}
morePanel.append(featureCards());
const textGrid=document.createElement('div');textGrid.className='nexdo-mega-links';
for(const group of [categories.slice(0,5),[...categories.slice(5),extra]]){
 const column=document.createElement('div');column.className='nexdo-mega-column';
 for(const [key,path] of group)column.append(item(key,path));textGrid.append(column);
}
morePanel.append(textGrid);
more.append(morePanel);desktop.append(more,item('blog','/blog/'));
// Mobile header language icon, next to a separate menu icon (not inside the menu).
const language=document.createElement('details');language.className='site-lang-dropdown';
const languageButton=document.createElement('summary');languageButton.className='site-language-toggle';
languageButton.setAttribute('aria-label',w.language);languageButton.setAttribute('title',w.language);
languageButton.innerHTML=globe+'<span class="site-current-lang">'+locale.toUpperCase()+'</span>';
const languagePanel=document.createElement('div');languagePanel.className='site-language-panel';
languagePanel.append(langs());language.append(languageButton,languagePanel);
const menu=document.createElement('details');menu.className='site-mobile-menu';
const menuButton=document.createElement('summary');menuButton.className='site-menu-toggle';
menuButton.setAttribute('aria-label',w.menu);menuButton.innerHTML=burger+'<span class="sr-only">'+w.menu+'</span>';
const panel=document.createElement('div');panel.className='site-menu-panel';
const intro=document.createElement('div');intro.className='site-menu-heading';
const introTitle=document.createElement('strong');introTitle.textContent=w.explore;
const introSubtitle=document.createElement('span');introSubtitle.textContent=w.browse;intro.append(introTitle,introSubtitle);
panel.append(intro);
const main=document.createElement('nav');main.className='site-menu-links';
main.setAttribute('aria-label',w.explore);
for(const [key,path] of primary)main.append(item(key,path,'site-menu-primary site-menu-'+key));
panel.append(main);
const categoryDetails=document.createElement('details');categoryDetails.className='site-category-dropdown';
const categoryToggle=document.createElement('summary');categoryToggle.innerHTML='<span>'+w.categories+'</span>'+chevron;
categoryDetails.append(categoryToggle);
const categoryLinks=document.createElement('div');categoryLinks.className='site-menu-extra-links';
for(const [key,path] of categories)categoryLinks.append(item(key,path));
categoryDetails.append(featureCards(),categoryLinks);
if(categories.some(([key])=>active(key)))categoryDetails.open=true;
panel.append(categoryDetails);
const footer=document.createElement('div');footer.className='site-menu-footer';
footer.append(item(...extra),item('blog','/blog/'));panel.append(footer);
menu.append(menuButton,panel);root.append(language,menu);
if(window.__nexdoMountCatalogSearch)window.__nexdoMountCatalogSearch(desktop,panel,locale);
else import('/assets/catalog-search.js').then(({ mountCatalogSearch })=>{
 mountCatalogSearch(desktop,panel,locale);
}).catch(()=>{});

// Shared design system is loaded once for every existing and future page, including generated catalogs.
if(!document.querySelector('link[data-nexdo-design]')){
 const style=document.createElement('link');style.rel='stylesheet';style.href='/assets/nexdo-design-system.css';style.dataset.nexdoDesign='1';document.head.appendChild(style);
 const flat=document.createElement('link');flat.rel='stylesheet';flat.href='/assets/nexdo-flat-glass.css';flat.dataset.nexdoFlatGlass='1';document.head.appendChild(flat);
 const brandStyle=document.createElement('link');brandStyle.rel='stylesheet';brandStyle.href='/assets/brand-flip-cards.css';brandStyle.dataset.nexdoBrandStyle='1';document.head.appendChild(brandStyle);
 const detailStyle=document.createElement('link');detailStyle.rel='stylesheet';detailStyle.href='/assets/detail-artwork.css';detailStyle.dataset.nexdoDetailArtwork='1';document.head.appendChild(detailStyle);
 if(!document.querySelector('link[href="/assets/site-detail.css"]')){const relatedStyle=document.createElement('link');relatedStyle.rel='stylesheet';relatedStyle.href='/assets/site-detail.css';relatedStyle.dataset.nexdoRelated='1';document.head.appendChild(relatedStyle);}
 const platformStyle=document.createElement('link');platformStyle.rel='stylesheet';platformStyle.href='/assets/platform-downloads.css';platformStyle.dataset.nexdoPlatformStyle='1';document.head.appendChild(platformStyle);
}
if(!document.querySelector('script[data-nexdo-experience],script[data-nexdo-critical-ui]')){
 const experience=document.createElement('script');experience.src='/assets/nexdo-experience.js';experience.dataset.nexdoExperience='1';document.head.appendChild(experience);
 const cards=document.createElement('script');cards.src='/assets/brand-flip-cards.js';cards.defer=true;cards.dataset.nexdoBrandFlip='1';document.head.appendChild(cards);
}
function closeDropdowns(except){
 for(const d of [language,menu,more])if(d!==except&&d.open)d.open=false;
}
menu.addEventListener('toggle',()=>{if(menu.open)closeDropdowns(menu);
 menuButton.setAttribute('aria-label',menu.open?w.close:w.menu);
 document.documentElement.classList.toggle('site-menu-open',menu.open&&matchMedia('(max-width: 960px)').matches);
});
language.addEventListener('toggle',()=>{if(language.open)closeDropdowns(language)});
function positionMega(){
 if(!more.open)return;
 const rect=summary.getBoundingClientRect(),width=Math.min(1050,innerWidth-32);
 morePanel.style.setProperty('--mega-left',Math.max(16,Math.min(rect.right-width,innerWidth-width-16))+'px');
 morePanel.style.setProperty('--mega-top',Math.min(rect.bottom+8,innerHeight-120)+'px');
}
more.addEventListener('toggle',()=>{if(more.open){closeDropdowns(more);positionMega()}});
window.addEventListener('scroll',positionMega,{passive:true});

document.addEventListener('pointerdown',e=>{
 if(menu.open&&!menu.contains(e.target))menu.open=false;
 if(language.open&&!language.contains(e.target))language.open=false;
 if(more.open&&!more.contains(e.target))more.open=false;
});
document.addEventListener('keydown',e=>{if(e.key==='Escape'){
 const open=[menu,language,more].find(d=>d.open);
 if(open){open.open=false;open.querySelector('summary')?.focus();}
}});
window.addEventListener('resize',()=>{if(innerWidth>960)closeDropdowns(null)},{passive:true});
})();
