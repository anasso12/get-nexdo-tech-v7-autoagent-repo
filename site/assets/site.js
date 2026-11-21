/* Accessible 100-tool filtering and flip cards. */
(()=>{'use strict';const $=id=>document.getElementById(id);const cards=Array.from(document.querySelectorAll('[data-card]'));const list=$('toolsGrid');let selected=null;let lastFocused=null;
const search=$('searchInput'),os=$('osFilter'),sort=$('sortFilter');
function filter(){if(!list)return;const q=(search?.value||'').trim().toLowerCase(),v=os?.value||'all';let shown=0;for(const c of cards){const yes=c.dataset.search.includes(q)&&(v==='all'||c.dataset.os.includes(v));c.hidden=!yes;if(yes)shown++;}if(sort?.value==='az'||sort?.value==='za'){const sorted=cards.slice().sort((a,b)=>(sort.value==='az'?1:-1)*a.dataset.name.localeCompare(b.dataset.name));sorted.forEach(c=>list.appendChild(c));}else cards.forEach(c=>list.appendChild(c));$('resultCount').textContent=shown+(document.documentElement.lang==='fr'?' outils':document.documentElement.lang==='ar'?' أداة':' tools');$('emptyState').style.display=shown?'none':'block';}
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

// GET.NEXDO V3 locale-aware text and progressive title typewriter.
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
(()=>{if(document.querySelector('script[data-nexdo-mobile-navigation]'))return;const s=document.createElement('script');s.src='/assets/mobile-nav.js';s.dataset.nexdoMobileNavigation='1';document.head.appendChild(s)})();

/* Future-generated pages load the shared optional-offer flow as well. */
(()=>{if(document.querySelector('script[src="/assets/download-gate.js"],script[data-nexdo-gateway]'))return;
const s=document.createElement('script');s.src='/assets/download-gate.js';s.defer=true;s.dataset.nexdoGateway='1';document.head.appendChild(s)})();
