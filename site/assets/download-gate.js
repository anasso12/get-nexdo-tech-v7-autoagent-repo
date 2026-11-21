/* GET.NEXDO shared official-download + optional partner-offer gateway.
 * Covers PC app download buttons/official links, App Store CTAs and Web game play.
 * No offer completion is required. Popup-blocker-safe fallback on mobile.
 */
(()=>{'use strict';
if(window.__nexdoDownloadGateReady)return;
window.__nexdoDownloadGateReady=true;
const KEY='get.nexdo.download.v1';
function valid(u){
 try{
  const x=new URL(u);
  const host=x.hostname.toLowerCase();
  if(x.protocol!=='https:'||x.username||x.password||!host||host==='localhost'||host==='get.nexdo.tech')return false;
  if(host==='127.0.0.1'||host==='0.0.0.0'||host==='::1'||host.endsWith('.localhost'))return false;
  if(/^10\.\d+\.\d+\.\d+$/.test(host)||/^192\.168\.\d+\.\d+$/.test(host))return false;
  if(/^172\.(1[6-9]|2\d|3[01])\.\d+\.\d+$/.test(host))return false;
  if(host.endsWith('.local')||host.endsWith('.internal'))return false;
  return true;
 }catch{return false}
}
function isCTA(el){
 if(el.matches('button[data-download], .unlock-action[data-download]')){
  return !!el.closest('[data-card], .detail-buttons, .flip-card, .detail-hero');
 }
 if(el.matches('a.back-link[href]')){
  return !!el.closest('[data-card], .detail-buttons, .flip-card, .detail-hero');
 }
 if(el.matches('a.v-btn[href]')){
  return !!el.closest('.v-card, .v-detail');
 }
 if(el.matches('a.detail-secondary[href]')){
  // Also cover alternative official installer links inside PC detail articles.
  return !!el.closest('.detail-buttons, .detail-content, .detail-hero');
 }
 return !!el.matches('a[data-nexdo-official][href]');
}
function selectedUrl(el){
 if(el.matches('a[href]'))return el.href;
 const wrap=el.closest('.flip-card, [data-card], .detail-buttons, .detail-hero');
 const official=wrap?.querySelector('a.back-link[href]')||document.querySelector('.detail-buttons a.back-link[href]');
 const slug=el.getAttribute('data-download')||el.closest('.flip-card')?.id;
 const os=window.NEXDO_USER_OS||'other';
 const direct=slug&&window.NEXDO_PC_DIRECT_URLS?.[slug]?.[os];
 return valid(direct)?direct:official?.href||'';
}
function appName(el){
 const context=el.closest('.flip-card, .v-card, .v-detail, .detail-hero, main');
 return (context?.querySelector('h2 a, h1, h3')?.textContent||el.getAttribute('data-download')||'Application').trim().slice(0,110);
}
function kind(el){
 if(location.pathname.match(/\/games\//))return 'game';
 if(location.pathname.match(/\/mobile\//))return 'mobile';
 return 'pc';
}
document.addEventListener('click',e=>{
 if(e.defaultPrevented||e.button!==0||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
 const target=e.target;
 if(!(target instanceof Element))return;
 const el=target.closest('button[data-download], .unlock-action[data-download], a.back-link[href], a.detail-secondary[href], a.v-btn[href], a[data-nexdo-official][href]');
 if(!el||!isCTA(el)||el.closest('#nexdo-offer-gateway'))return;
 const url=selectedUrl(el);
 if(!valid(url))return;
 e.preventDefault();e.stopImmediatePropagation();
 const data={url,name:appName(el),kind:kind(el),created:Date.now()};
 try{
  sessionStorage.setItem(KEY,JSON.stringify({...data,popupMode:true}));
  const locale=['fr','ar'].includes(document.documentElement.lang)?document.documentElement.lang:'en';
  const prefix=locale==='en'?'':'/'+locale;
  const gateway=prefix+'/locker.html?app='+encodeURIComponent(el.getAttribute('data-download')||data.kind);
  // Preserve the original PC flow when a popup is allowed: the real official
  // download opens in this tab and the optional partner page opens separately.
  // In-app browsers that block popups use the same-tab gateway instead.
  let popup=null;
  try{popup=window.open(gateway,'_blank')}catch{}
  if(popup){
   try{popup.sessionStorage.setItem(KEY,JSON.stringify({...data,popupMode:true}))}catch{}
   try{popup.opener=null}catch{}
   location.assign(url);
  }else{
   // Popup blocked: the same-tab locker has a SINGLE official continue button.
   sessionStorage.setItem(KEY,JSON.stringify({...data,popupMode:false}));
   location.assign(gateway);
  }
 }catch(err){
  console.warn('Optional partner gateway unavailable; opening official source',err);
  location.assign(url);
 }
},true);
})();
