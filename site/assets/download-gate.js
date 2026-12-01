/* NEXDO: catalog navigation and separate, opt-in sponsored offers. */
(()=>{'use strict';
if(window.__nexdoDownloadGateReady)return;
window.__nexdoDownloadGateReady=true;
const APP_DETAIL_PATH=/^\/(?:fr\/|ar\/)?(?:apps|mobile\/apps|games\/apps|wordpress-plugins\/apps|ai-tools\/apps|mcp\/apps|browser-extensions\/apps|tv-apps\/apps)\/[^/]+\/?(?:index\.html)?$/;
const SMART_LINK='https://hub.hoprly.com/s?p=o0J6y2e3W0TU7Js';
function internalAppPage(card){
 const link=card.querySelector('.app-detail-link[href], .nexdo-brand-detail[href], .v-card-intro h2 a[href], h2 a[href], a.v-image[href], .nexdo-flip-download[href]');
 if(!link)return null;
 try{
  const url=new URL(link.getAttribute('href'),location.href);
  if(url.origin!==location.origin)return null;
  const path=url.pathname;
  return APP_DETAIL_PATH.test(path)?path+url.search:null;
 }catch{return null}
}
// Capture before legacy catalog click handlers, so the home/category pages
// can NEVER open an external store or Smart Link.
document.addEventListener('click',e=>{
 if(e.defaultPrevented||e.button!==0||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
 const target=e.target;
 if(!(target instanceof Element))return;
 const card=target.closest('.flip-card[data-card],.v-card,.nexdo-brand-featured,.nexdo-featured-card');
 if(!card)return;
 const clicked=target.closest('a,button');
 if(!clicked||!clicked.matches('.unlock-action,[data-download],.nexdo-flip-download,.v-btn,.back-link'))return;
 const detail=internalAppPage(card)||(
  card.matches('.nexdo-brand-featured,.nexdo-featured-card')
   ? card.querySelector('a.nexdo-flip-download[href]')?.getAttribute('href'):null);
 if(!detail)return;
 e.preventDefault();e.stopImmediatePropagation();
 location.assign(detail);
},true);
// Share one handler across download, play, website and source links on app details.
// Ordinary same-site links always retain the current browsing context.
document.addEventListener('click',e=>{
 const a=e.target instanceof Element?e.target.closest('a[href]'):null;
 if(!a)return;
 try{const u=new URL(a.href,location.href);if(u.origin===location.origin)a.removeAttribute('target')}catch{}
},true);

// One banner, immediately after the page hero; no sponsored redirects on official links.
function sponsoredBanner(){
 if(document.querySelector('[data-nexdo-sponsored]')||document.querySelector('meta[name="robots"][content*="noindex"]'))return;
 const main=document.querySelector('main');if(!main)return;
 const hero=main.querySelector('.detail-hero,.v-detail,.v-hero,.blog-hero,.nexdo-category-hero,.hero,.nexdo-policy-intro,.blog-article-hero,.article-hero')||
   main.querySelector('.v-detail .v-detail-head,.v-detail .v-detail-top,article > header')||
   main.querySelector('h1')?.parentElement;
 if(!hero||hero===main||!main.contains(hero))return;
 const lang=(document.documentElement.lang||'en').slice(0,2);
 const copy={
 en:[
 ['Discover Premium Tech Deals','Explore offers from our advertising partners.','Explore Partner Offers'],
 ['What Else Is Out There?','Discover digital promotions from our partners.','Discover Partner Deals'],
 ['Explore Beyond the Download','Browse optional offers for your digital journey.','View Sponsored Offers'],
 ['Your Next Tech Discovery','Explore partner promotions at your own pace.','Explore Offers'],
 ['A Fresh Look at Digital Deals','See what our advertising partners are offering.','Browse Partner Deals'],
 ['Make Room for New Discoveries','Discover optional digital offers beyond the catalog.','Discover Offers'],
 ['Curious About More?','Take a look at promotions from our advertising partners.','View Partner Offers'],
 ['Find Something Different','Explore a selection of optional partner promotions.','Browse Offers'],
 ['Discover New Possibilities','See available partner promotions; terms may vary.','Explore Partner Deals']],
 fr:[
 ['Découvrez les offres Tech','Explorez les offres de nos partenaires publicitaires.','Explorer les offres partenaires'],
 ['Et si vous exploriez davantage ?','Découvrez les promotions numériques de nos partenaires.','Découvrir les offres'],
 ['Au-delà du téléchargement','Parcourez les offres facultatives de nos partenaires.','Voir les offres sponsorisées'],
 ['Votre prochaine découverte Tech','Explorez les promotions partenaires à votre rythme.','Explorer les offres'],
 ['Un nouveau regard sur les offres','Découvrez les promotions de nos partenaires publicitaires.','Parcourir les offres'],
 ['Place aux découvertes','Découvrez des offres numériques facultatives en dehors du catalogue.','Découvrir les offres'],
 ['Envie d’en savoir plus ?','Consultez les promotions de nos partenaires publicitaires.','Voir les offres partenaires'],
 ['Découvrez autre chose','Explorez des promotions partenaires facultatives.','Parcourir les offres'],
 ['Explorez de nouvelles possibilités','Consultez les promotions disponibles ; les conditions peuvent varier.','Explorer les offres partenaires']],
 ar:[
 ['اكتشف العروض التقنية المميزة','استكشف عروض شركائنا الإعلانيين.','استكشف عروض الشركاء'],
 ['ماذا يمكنك اكتشافه أيضاً؟','تعرّف على العروض الرقمية من شركائنا.','اكتشف عروض الشركاء'],
 ['اكتشف ما وراء التحميل','تصفح عروضاً اختيارية لرحلتك الرقمية.','عرض الإعلانات الممولة'],
 ['اكتشافك التقني القادم','استكشف عروض الشركاء بالوتيرة التي تناسبك.','استكشف العروض'],
 ['نظرة جديدة على العروض الرقمية','تعرّف على عروض شركائنا الإعلانيين.','تصفح عروض الشركاء'],
 ['مساحة لاكتشافات جديدة','اكتشف عروضاً رقمية اختيارية خارج الدليل.','اكتشف العروض'],
 ['هل ترغب في اكتشاف المزيد؟','ألق نظرة على عروض شركائنا الإعلانيين.','عرض عروض الشركاء'],
 ['اكتشف شيئاً مختلفاً','استكشف عروضاً اختيارية من الشركاء.','تصفح العروض'],
 ['اكتشف إمكانات جديدة','اطلع على العروض المتاحة؛ قد تختلف الشروط.','استكشف عروض الشركاء']]
 };
 const labels={en:['Sponsored · Partner offers','Optional · Not required for downloads','Pause offer rotation','Resume offer rotation'],fr:['Sponsorisé · Offres partenaires','Facultatif · Non requis pour télécharger','Mettre en pause','Reprendre le défilement'],ar:['إعلان ممول · عروض الشركاء','اختياري · غير مطلوب للتحميل','إيقاف التبديل','استئناف التبديل']};
 const slides=copy[lang]||copy.en,w=labels[lang]||labels.en;
 const el=(tag,cls,value)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(value)n.textContent=value;return n};
 const section=el('section','nexdo-sponsored');section.dataset.nexdoSponsored='1';section.setAttribute('aria-label',w[0]);
 const art=el('div','nexdo-sponsored-art');art.setAttribute('aria-hidden','true');
 const content=el('div','nexdo-sponsored-copy'),label=el('span','nexdo-sponsored-label',w[0]),title=el('h2'),desc=el('p'),cta=el('a','nexdo-sponsored-cta'),note=el('small',null,w[1]),pause=el('button','nexdo-sponsored-pause','Ⅱ');
 cta.href=SMART_LINK;cta.target='_blank';cta.rel='sponsored nofollow noopener noreferrer';pause.type='button';pause.setAttribute('aria-label',w[2]);pause.setAttribute('aria-pressed','false');
 content.append(label,title,desc,cta,note);section.append(art,content,pause);
 const css=document.createElement('link');css.rel='stylesheet';css.href='/assets/sponsored-offer.css';document.head.append(css);
 let index=0,paused=false;const reduced=window.matchMedia?.('(prefers-reduced-motion: reduce)');
 function show(){const [h,d,b]=slides[index];title.textContent=h;desc.textContent=d;cta.textContent=b+' ↗';section.dataset.design=['gift','chip','rings'][index%3];if(index&&art.animate&&!reduced?.matches)art.animate([{opacity:.35},{opacity:1}],{duration:350,easing:'ease-out'})}
 show();hero.after(section);
 // Owner-requested non-blocking home-only promotion. External offer remains opt-in.
 if(/^\/(?:(?:fr|ar)\/)?(?:index\.html)?$/.test(location.pathname))scheduleOfferPopup(hero,slides[0],w,lang,el);
const timer=window.setInterval(()=>{if(!section.isConnected){clearInterval(timer);return}if(paused||reduced?.matches||document.hidden||section.contains(document.activeElement)||section.matches(':hover'))return;index=(index+1)%slides.length;show()},5000);
 pause.addEventListener('click',()=>{paused=!paused;pause.textContent=paused?'▶':'Ⅱ';pause.setAttribute('aria-pressed',String(paused));pause.setAttribute('aria-label',w[paused?3:2])});
 if(reduced?.matches)pause.hidden=true;
}
// Local pinned Lottie renderer; only load when the homepage offer is actually shown.
let giftPlayerPromise;
function loadGiftPlayer(){
 if(window.lottie?.loadAnimation)return Promise.resolve(window.lottie);
 if(!giftPlayerPromise)giftPlayerPromise=new Promise((resolve,reject)=>{
  const script=document.createElement('script');script.src='/assets/vendor/lottie-light-5.12.2.min.js';script.async=true;
  script.onload=()=>window.lottie?.loadAnimation?resolve(window.lottie):reject(new Error('Lottie renderer unavailable'));
  script.onerror=()=>reject(new Error('Lottie renderer failed'));document.head.append(script);
 }).catch(error=>{giftPlayerPromise=null;throw error});
 return giftPlayerPromise;
}
function mountGift(popup,host,reduced){
 let animation=null,disposed=false,ready=false;
 const sync=()=>{
  if(!animation||!ready||disposed)return;
  if(reduced?.matches){animation.goToAndStop(58,true);return}
  if(document.hidden||popup.hasAttribute('data-animation-paused'))animation.pause();else animation.play();
 };
 Promise.all([loadGiftPlayer(),fetch('/assets/animations/gift-box-white.json').then(r=>{if(!r.ok)throw new Error('Gift asset unavailable');return r.json()})]).then(([player,data])=>{
  if(disposed||!popup.isConnected)return;
  // Keep the uploaded JSON intact on disk; omit only its opaque white background in the renderer.
  data.layers=data.layers.filter(layer=>!(layer.ty===1&&layer.nm==='White Solid 1'));
  animation=player.loadAnimation({container:host,renderer:'svg',loop:true,autoplay:false,animationData:data,rendererSettings:{preserveAspectRatio:'xMidYMid meet',progressiveLoad:false}});
  animation.addEventListener('DOMLoaded',()=>{if(disposed)return;ready=true;popup.dataset.giftReady='1';sync()});
  animation.addEventListener('data_failed',()=>{if(!disposed){animation?.destroy();animation=null;ready=false;delete popup.dataset.giftReady}});
 }).catch(()=>{if(!disposed)delete popup.dataset.giftReady});
 document.addEventListener('visibilitychange',sync);reduced?.addEventListener?.('change',sync);
 return {sync,destroy(){disposed=true;document.removeEventListener('visibilitychange',sync);reduced?.removeEventListener?.('change',sync);animation?.destroy();animation=null}};
}
function scheduleOfferPopup(hero,copy,labels,lang,el){
 const key='nexdo-partner-popup-shown-v2';
 try{if(sessionStorage[key])return}catch{}
 const strings={en:['Close sponsored offer','Not now','Pause background animation','Resume background animation'],fr:['Fermer l’offre sponsorisée','Pas maintenant','Mettre l’animation en pause','Reprendre l’animation'],ar:['إغلاق العرض الممول','ليس الآن','إيقاف حركة الخلفية','استئناف حركة الخلفية']}[lang]||['Close sponsored offer','Not now','Pause background animation','Resume background animation'];
 let opened=false;
 function open(){
  if(opened)return;
  if(document.hidden){const resume=()=>{if(!document.hidden){document.removeEventListener('visibilitychange',resume);open()}};document.addEventListener('visibilitychange',resume);return;}
  // Never interrupt a consent decision or keyboard entry. Wait until the page is free.
  const consent=document.querySelector('.nexdo-cookie-panel');
  const active=document.activeElement;
  if((consent&&consent.getClientRects().length&&!consent.hidden)||active?.matches('input,textarea,select,[contenteditable="true"]')){
   window.setTimeout(open,1000);return;
  }
  opened=true;
  const popup=el('aside','nexdo-sponsored nexdo-offer-popup');
  popup.dataset.nexdoOfferPopup='1';popup.dataset.design='gift';
  popup.setAttribute('role','region');popup.setAttribute('aria-label',labels[0]);
  const art=el('div','nexdo-sponsored-art');art.setAttribute('aria-hidden','true');
  const original=hero.querySelector('.nexdo-hero-wall');
  if(original){
   const wall=original.cloneNode(true);
   wall.classList.add('nexdo-offer-popup-wall');wall.setAttribute('aria-hidden','true');wall.setAttribute('inert','');
   // Reuse actual hero icons; keep the popup lightweight.
   [...wall.querySelectorAll('.nexdo-hero-column')].slice(4).forEach(n=>n.remove());
   for(const track of wall.querySelectorAll('.nexdo-hero-track'))[...track.children].slice(4).forEach(n=>n.remove());
   popup.append(wall);
  }
  const content=el('div','nexdo-sponsored-copy'),label=el('span','nexdo-sponsored-label',labels[0]);
  const title=el('h2',null,copy[0]),desc=el('p',null,copy[1]),cta=el('a','nexdo-sponsored-cta',copy[2]+' ↗'),note=el('small',null,labels[1]);
  cta.href=SMART_LINK;cta.target='_blank';cta.rel='sponsored nofollow noopener noreferrer';
  const close=el('button','nexdo-offer-popup-close','×');close.type='button';close.setAttribute('aria-label',strings[0]);
  const later=el('button','nexdo-offer-popup-later',strings[1]);later.type='button';
  const pause=el('button','nexdo-offer-popup-pause','Ⅱ');pause.type='button';pause.setAttribute('aria-label',strings[2]);pause.setAttribute('aria-pressed','false');
  const reduced=window.matchMedia?.('(prefers-reduced-motion: reduce)');
  const gift=el('div','nexdo-offer-gift');gift.setAttribute('aria-hidden','true');gift.setAttribute('inert','');
  let giftController=null;
  if(reduced?.matches)pause.hidden=true;
  pause.addEventListener('click',()=>{const paused=popup.toggleAttribute('data-animation-paused');pause.textContent=paused?'▶':'Ⅱ';pause.setAttribute('aria-label',strings[paused?3:2]);pause.setAttribute('aria-pressed',String(paused));giftController?.sync()});
  function dismiss(){giftController?.destroy();document.removeEventListener('keydown',escape);popup.remove()}
  function escape(event){if(event.key==='Escape'&&!event.defaultPrevented)dismiss()}
  close.addEventListener('click',dismiss);later.addEventListener('click',dismiss);cta.addEventListener('click',()=>window.setTimeout(dismiss,0));
  document.addEventListener('keydown',escape);
  content.append(label,title,desc,cta,note,later);popup.append(art,gift,content,pause,close);document.body.append(popup);giftController=mountGift(popup,gift,reduced);
  try{sessionStorage[key]='1'}catch{}
 }
 window.setTimeout(open,5000);
}
sponsoredBanner();
})();
