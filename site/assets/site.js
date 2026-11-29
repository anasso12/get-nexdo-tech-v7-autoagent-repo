/* Accessible 100-tool filtering and flip cards. */
(()=>{'use strict';const $=id=>document.getElementById(id);const cards=Array.from(document.querySelectorAll('[data-card]'));const list=$('toolsGrid');let selected=null;let lastFocused=null;
const search=$('searchInput'),os=$('osFilter'),sort=$('sortFilter');
// The homepage is a five-category slider catalog; category pages retain their grid.
const isHome=/^\/(?:(?:fr|ar)\/)?(?:index\.html)?$/.test(location.pathname);
const lang=document.documentElement.lang||'en';
const categoryMeta={
 Security:{en:'Security & Privacy',fr:'Sécurité et confidentialité',ar:'الأمان والخصوصية',path:'security-tools.html'},
 Productivity:{en:'Work & Productivity',fr:'Travail et productivité',ar:'العمل والإنتاجية',path:'productivity-apps.html'},
 Creative:{en:'Creative Software',fr:'Logiciels créatifs',ar:'برامج التصميم والإبداع',path:'creative-software.html'},
 Utilities:{en:'System & Utilities',fr:'Système et utilitaires',ar:'النظام والأدوات',path:'system-utilities.html'},
 Developer:{en:'Developer Tools',fr:'Outils développeur',ar:'أدوات المطورين',path:'developer-tools.html'}
};
const order=['Security','Productivity','Creative','Utilities','Developer'];
const viewAll={en:'View category',fr:'Voir la catégorie',ar:'عرض القسم'};
const prev={en:'Previous applications',fr:'Applications précédentes',ar:'التطبيقات السابقة'};
const next={en:'Next applications',fr:'Applications suivantes',ar:'التطبيقات التالية'};
function filter(){
 if(!list)return;
 const q=(search?.value||'').trim().toLowerCase(),v=os?.value||'all';
 if(v.startsWith('go:')){location.assign(v.slice(3));return;}
 const matched=cards.filter(c=>((c.dataset.search||'').includes(q))&&(v==='all'||(v.startsWith('cat:')?c.dataset.filterCategory===v.slice(4):c.hasAttribute('data-filter-platforms')?c.dataset.filterPlatforms.split('|').includes(v):(c.dataset.os||'').includes(v))));
 const direction=sort?.value==='az'?1:sort?.value==='za'?-1:0;
 if(direction)matched.sort((a,b)=>direction*(a.dataset.name||'').localeCompare(b.dataset.name||''));
 for(const c of cards)c.hidden=!matched.includes(c);
 if(isHome){
  list.classList.add('home-category-catalog');
  const fragment=document.createDocumentFragment();
  for(const cat of order){
   const group=matched.filter(c=>c.dataset.cat===cat);
   if(!group.length)continue;
   const meta=categoryMeta[cat];
   const section=document.createElement('section');
   section.className='home-category-row';
   section.dataset.category=cat;
   const head=document.createElement('div');head.className='home-category-heading';
   const heading=document.createElement('div');heading.className='home-category-heading-text';
   const eyebrow=document.createElement('span');eyebrow.className='home-category-eyebrow';
   eyebrow.textContent='NEXDO / '+cat.toUpperCase();
   const title=document.createElement('h3');title.textContent=meta[lang]||meta.en;
   const count=document.createElement('span');count.className='home-category-count';
   count.textContent=String(group.length).padStart(2,'0');
   heading.append(eyebrow,title,count);
   const actions=document.createElement('div');actions.className='home-category-actions';
   const path=(lang==='en'?'':'/'+lang+'/')+(lang==='en'?'': '')+meta.path;
   const see=document.createElement('a');see.className='home-category-view';
   see.href=path.startsWith('/')?path:'/'+path;
   see.textContent=viewAll[lang]||viewAll.en;
   const left=document.createElement('button');left.type='button';left.className='home-slider-arrow home-slider-prev';
   left.setAttribute('aria-label',prev[lang]||prev.en);left.textContent='‹';
   const right=document.createElement('button');right.type='button';right.className='home-slider-arrow home-slider-next';
   right.setAttribute('aria-label',next[lang]||next.en);right.textContent='›';
   actions.append(see,left,right);head.append(heading,actions);
   const track=document.createElement('div');track.className='home-category-track';
   track.setAttribute('role','group');track.setAttribute('aria-label',title.textContent);
   for(const c of group)track.append(c);
   const advance=direction=>{
    const first=track.firstElementChild;
    const gap=parseFloat(getComputedStyle(track).columnGap)||0;
    const step=first?first.getBoundingClientRect().width+gap:track.clientWidth;
    track.scrollBy({left:direction*step,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});
   };
   left.addEventListener('click',()=>advance(-1));
   right.addEventListener('click',()=>advance(1));
   // Native touch scrolling remains enabled; suppress only the synthetic click after a swipe.
   let touchStart=null;
   track.addEventListener('touchstart',e=>{const t=e.touches[0];touchStart=t?{x:t.clientX,y:t.clientY}:null},{passive:true});
   track.addEventListener('touchmove',e=>{const t=e.touches[0];if(touchStart&&t&&Math.abs(t.clientX-touchStart.x)>9&&Math.abs(t.clientX-touchStart.x)>Math.abs(t.clientY-touchStart.y)){suppressUntil=Date.now()+450}},{passive:true});
   track.addEventListener('touchend',()=>{touchStart=null},{passive:true});
   track.addEventListener('touchcancel',()=>{touchStart=null},{passive:true});
   let drag=null,suppressUntil=0;
   track.addEventListener('pointerdown',e=>{if(e.pointerType!=='mouse'||e.button!==0)return;drag={id:e.pointerId,x:e.clientX,left:track.scrollLeft,moved:false}});
   track.addEventListener('pointermove',e=>{if(!drag||e.pointerId!==drag.id)return;const delta=e.clientX-drag.x;if(!drag.moved&&Math.abs(delta)>7){drag.moved=true;track.setPointerCapture?.(e.pointerId);track.classList.add('is-dragging')}if(drag.moved){e.preventDefault();track.scrollLeft=drag.left-delta}});
   const endDrag=()=>{if(drag?.moved)suppressUntil=Date.now()+350;drag=null;track.classList.remove('is-dragging')};
   track.addEventListener('pointerup',endDrag);track.addEventListener('pointercancel',endDrag);track.addEventListener('lostpointercapture',endDrag);
   track.addEventListener('click',e=>{if(Date.now()<suppressUntil){e.preventDefault();e.stopImmediatePropagation()}},true);
   track.addEventListener('dragstart',e=>e.preventDefault());
   section.append(head,track);fragment.append(section);
  }
  list.replaceChildren(fragment);
  document.body.classList.add('nexdo-home-sliders');
 }else{
  document.body.classList.remove('nexdo-home-sliders');
  list.classList.remove('home-category-catalog');
  const shown=direction?matched:cards.filter(c=>matched.includes(c));
  list.replaceChildren(...shown);
 }
 if($('resultCount'))$('resultCount').textContent=matched.length+(lang==='fr'?' outils':lang==='ar'?' أداة':' tools');
 if($('emptyState'))$('emptyState').style.display=matched.length?'none':'block';
}
search?.addEventListener('input',filter);os?.addEventListener('change',filter);sort?.addEventListener('change',filter);if(list)filter();
// Entire front face is a tap target. Native click (not touchstart) avoids accidental flips while scrolling.
for (const c of cards) {
 const opener=c.querySelector('.flip-open'), close=c.querySelector('.back-close');
 const show=(open,keyboard=false)=>{
  c.classList.toggle('flipped',open);
  opener?.setAttribute('aria-expanded',String(open));
  if(keyboard){const focusTarget=open?c.querySelector('.unlock-action'):opener;focusTarget?.focus({preventScroll:true});}
 };
 opener?.setAttribute('aria-expanded','false');
 opener?.setAttribute('aria-controls',c.id+'-details');
 const back=c.querySelector('.back');if(back)back.id=c.id+'-details';
 c.addEventListener('click',e=>{
  const t=e.target;
  if(t.closest('[data-download], .back-link, .app-detail-link')) return; // never interrupt actual download/navigation
  if(t.closest('.back-close')){show(false,e.detail===0);return;}
  if(t.closest('.front')){show(true,e.detail===0);return;}
  // On touch devices, tapping empty space on the back also returns to the front.
  if(t.closest('.back') && window.matchMedia('(hover:none), (pointer:coarse)').matches){show(false,false);}
 });
}
const CONFIG={live:false,approvedLockerUrl:null,verificationEndpoint:null};let previousOverflow='';
function status(msg){const e=$('statusBox');e.textContent=msg;e.classList.add('show');}
function openModal(c){lastFocused=document.activeElement;selected=c;const name=c.querySelector('.front h3').textContent;const locale=document.documentElement.lang; $('modalTitle').textContent=(locale==='fr'?'Guide bonus : ':locale==='ar'?'الدليل الإضافي: ':'Unlock setup guide: ')+name; $('modalDesc').textContent=(locale==='fr'?'Notre guide complémentaire pour '+name+' est facultatif. Le logiciel reste disponible directement chez son éditeur.':locale==='ar'?'دليلنا الإضافي الخاص بـ '+name+' اختياري. التطبيق متاح دائماً من موقع المطور الرسمي.':'Our original '+name+' guide is optional. The software itself remains available from its publisher.');const target=c.querySelector('.back-link');$('officialLink').href=target.href;$('statusBox').classList.remove('show');$('modalBack').classList.add('show');previousOverflow=document.body.style.overflow;document.body.style.overflow='hidden';$('closeModal').focus();}
function closeModal(){$('modalBack').classList.remove('show');document.body.style.overflow=previousOverflow;lastFocused?.focus?.();}
$('closeModal')?.addEventListener('click',closeModal);$('modalBack')?.addEventListener('click',e=>{if(e.target===$('modalBack'))closeModal();});document.addEventListener('keydown',e=>{if(e.key==='Escape'&&$('modalBack')?.classList.contains('show'))closeModal();if(e.key==='Tab'&&$('modalBack')?.classList.contains('show')){const all=Array.from($('modalBack').querySelectorAll('button,a[href]')).filter(x=>!x.disabled);const ix=all.indexOf(document.activeElement);if(e.shiftKey&&ix===0){e.preventDefault();all.at(-1).focus();}else if(!e.shiftKey&&ix===all.length-1){e.preventDefault();all[0].focus();}}});
$('offerAction')?.addEventListener('click',()=>{if(!CONFIG.live||!CONFIG.approvedLockerUrl){status('Preview: approved Content Locker is not configured. The publisher must authorize your website and traffic source before this button can open an offer.');return;}status('Use only AdBlueMedia’s verified, provider-documented Locker integration. Do not direct-link to Locker Only offers or guess tracking parameters.');});
$('verifyAction')?.addEventListener('click',async()=>{if(!CONFIG.live||!CONFIG.verificationEndpoint){status('Preview: no authenticated conversion verification backend is connected. We cannot unlock on a click, page return or a self-reported completion.');return;}status('Checking requires a trusted server session and provider-authenticated conversion event. Configure this only after receiving official integration documentation.');});
if($('year'))$('year').textContent=new Date().getFullYear();
})();

// NEXDO V3 locale-aware text and progressive title typewriter.
(()=>{'use strict';
const b=document.body,lang=document.documentElement.lang||'en';
const i18n=JSON.parse(b.getAttribute('data-js-text')||'[]');
const target=document.querySelector('[data-typewriter]');
if(target && !window.matchMedia('(prefers-reduced-motion: reduce)').matches){
 const full=target.textContent.trim();if(full){target.textContent='';target.classList.add('typed');let i=0;
 const timer=setInterval(()=>{target.textContent=full.slice(0,++i);if(i>=full.length){clearInterval(timer);target.classList.remove('typed');}},58);}}
const cards=document.querySelectorAll('[data-card]');const fallback=(el)=>{const img=el.currentTarget||el.target;const url=img?.dataset?.fallback;if(url && img.getAttribute('src')!==url){img.onerror=null;img.src=url;img.alt=(img.alt||'')+' — illustrative fallback';}};
for(const img of document.querySelectorAll('img[data-fallback]')){img.addEventListener('error',fallback,{once:true});}
const status=document.getElementById('statusBox');
const tell=(s)=>{if(status){status.textContent=s;status.classList.add('show')}};
const off=document.getElementById('offerAction'),ver=document.getElementById('verifyAction');
// Override preview-only messages from original script via capturing click listeners; do not bypass conversion verification.
if(off)off.addEventListener('click',e=>{e.stopImmediatePropagation();tell(i18n[0]||'Content Locker not connected.');},true);
if(ver)ver.addEventListener('click',e=>{e.stopImmediatePropagation();tell(i18n[1]||'No verification backend.');},true);
const search=document.getElementById('searchInput');if(search){search.addEventListener('input',()=>{const empty=document.getElementById('emptyState');if(empty)empty.textContent=b.dataset.noTools||'';});}
})();

/* Shared language-first mobile header. Load once on any PC catalog page. */
(()=>{if(document.querySelector('script[data-nexdo-mobile-navigation],script[data-nexdo-critical-ui],script[src="/assets/mobile-nav.js"]'))return;const s=document.createElement('script');s.src='/assets/mobile-nav.js';s.dataset.nexdoMobileNavigation='1';document.head.appendChild(s)})();

/* Future-generated pages load the shared optional-offer flow as well. */
(()=>{if(document.querySelector('script[src="/assets/download-gate.js"],script[data-nexdo-gateway]'))return;
const s=document.createElement('script');s.src='/assets/download-gate.js';s.defer=true;s.dataset.nexdoGateway='1';document.head.appendChild(s)})();
