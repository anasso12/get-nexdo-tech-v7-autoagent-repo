/* GET.NEXDO: Catalog download buttons navigate to internal app detail pages.
   Only verified platform CTAs on an app detail open a Smart Link in a new tab
   while the original tab navigates to the official publisher/store URL.
   Partner links are optional, not a prerequisite for official downloads. */
(()=>{'use strict';
if(window.__nexdoDownloadGateReady)return;
window.__nexdoDownloadGateReady=true;
const SMART_LINK='https://hub.hoprly.com/s?p=o0J6y2e3W0TU7Js';
function officialUrl(url){
 try{
  const u=new URL(url,location.href);
  const host=u.hostname.toLowerCase();
  if(u.protocol!=='https:'||u.username||u.password||!host||
     host==='get.nexdo.tech'||host==='localhost'||host.endsWith('.localhost')||
     host.endsWith('.internal')||host.endsWith('.local'))return null;
  if(host==='127.0.0.1'||host==='0.0.0.0'||/^10\./.test(host)||
     /^192\.168\./.test(host)||/^172\.(1[6-9]|2\d|3[01])\./.test(host))return null;
  return u.href;
 }catch{return null}
}
function internalAppPage(card){
 const link=card.querySelector('.app-detail-link[href], .nexdo-brand-detail[href], .v-card-intro h2 a[href], h2 a[href], a.v-image[href], .nexdo-flip-download[href]');
 if(!link)return null;
 try{
  const url=new URL(link.getAttribute('href'),location.href);
  if(url.origin!==location.origin)return null;
  const path=url.pathname;
  return /^\/(?:fr\/|ar\/)?(?:apps|mobile\/apps|games\/apps)\/[^/]+\/?(?:index\.html)?$/.test(path)?path+url.search:null;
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
// Smart Link belongs exclusively to platform download buttons in app detail pages.
document.addEventListener('click',e=>{
 if(e.defaultPrevented||e.button!==0||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
 const target=e.target;
 if(!(target instanceof Element))return;
 const anchor=target.closest('a.nexdo-platform-download[data-nexdo-official][href]');
 if(!anchor||!anchor.closest('.detail-hero .nexdo-platform-grid, .v-detail .nexdo-platform-grid'))return;
 const source=officialUrl(anchor.href);
 if(!source)return; // Keep native link behavior if URL cannot be validated.
 e.preventDefault();e.stopImmediatePropagation();
 try{
  const popup=window.open(SMART_LINK,'_blank');
  if(popup)try{popup.opener=null}catch{}
 }catch(err){console.info('Smart Link popup blocked; official source remains available.',err);}
 // The official destination never depends on the Smart Link popup succeeding.
 location.assign(source);
},true);
})();
