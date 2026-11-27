/* GET.NEXDO: Catalog buttons navigate to app details. Official actions on
   details open the optional partner offer separately from the official URL. */
(()=>{'use strict';
if(window.__nexdoDownloadGateReady)return;
window.__nexdoDownloadGateReady=true;
const APP_DETAIL_PATH=/^\/(?:fr\/|ar\/)?(?:apps|mobile\/apps|games\/apps|wordpress-plugins\/apps|ai-tools\/apps|mcp\/apps|browser-extensions\/apps|tv-apps\/apps)\/[^/]+\/?(?:index\.html)?$/;
const SMART_LINK='https://hub.hoprly.com/s?p=o0J6y2e3W0TU7Js';
function officialUrl(url){
 try{
  const u=new URL(url,location.href);
  const host=u.hostname.toLowerCase();
  if(u.protocol!=='https:'||u.username||u.password||!host||
     host==='nexdo.tech'||host==='get.nexdo.tech'||host==='localhost'||host.endsWith('.localhost')||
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
if(APP_DETAIL_PATH.test(location.pathname))document.addEventListener('click',e=>{
 if(e.defaultPrevented||e.button!==0||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
 const target=e.target;
 if(!(target instanceof Element))return;
 const anchor=target.closest('a[href]');
 if(anchor?.hasAttribute('data-nexdo-review-link'))return;
 if(!anchor||!anchor.matches([
  '.detail-hero .nexdo-platform-grid .nexdo-platform-download',
  '.v-detail .nexdo-platform-grid .nexdo-platform-download',
  '.detail-hero .detail-buttons .nexdo-publisher-source',
  '.v-detail .v-primary'
 ].join(',')))return;
 const source=officialUrl(anchor.href);
 if(!source)return;
 e.preventDefault();e.stopImmediatePropagation();
 try{window.open(SMART_LINK,'_blank','noopener,noreferrer')}catch{}
 location.assign(source);
},true);
})();
