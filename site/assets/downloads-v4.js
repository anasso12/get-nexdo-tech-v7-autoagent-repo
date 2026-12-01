(()=>{'use strict';const doc=document.documentElement;const lang=doc.lang||'en';const OS=(()=>{const s=navigator.userAgent.toLowerCase();return s.includes('mac')?'mac':s.includes('windows')?'win':s.includes('linux')?'linux':'other'})();
const direct={"visual-studio-code": {"win": "https://update.code.visualstudio.com/latest/win32-x64-user/stable", "mac": "https://update.code.visualstudio.com/latest/darwin-universal/stable", "linux": "https://update.code.visualstudio.com/latest/linux-deb-x64/stable"}, "firefox": {"win": "https://download.mozilla.org/?product=firefox-latest-ssl&os=win64&lang=en-US", "mac": "https://download.mozilla.org/?product=firefox-latest-ssl&os=osx&lang=en-US", "linux": "https://download.mozilla.org/?product=firefox-latest-ssl&os=linux64&lang=en-US"}, "7-zip": {"win": "https://github.com/ip7z/7zip/releases/download/26.06/7z2606-x64.exe"}};
window.NEXDO_PC_DIRECT_URLS=direct;window.NEXDO_USER_OS=OS;
function allowed(u){try{const url=new URL(u);return url.protocol==='https:';}catch{return false}}
function navigate(url){if(!allowed(url))return;window.location.assign(url)}
function download(card){
 // Catalog entries are discovery only. The publisher/locker flow lives
 // exclusively on the dedicated application detail page.
 const link=card.querySelector('.app-detail-link[href],.nexdo-brand-detail[href]');
 if(!link)return;
 try{
  const url=new URL(link.getAttribute('href'),location.href);
  if(url.origin!==location.origin)return;
  if(!/^\/(?:fr\/|ar\/)?apps\/[^/]+\/?(?:index\.html)?$/.test(url.pathname))return;
  navigate(url.href);
 }catch(err){console.warn('App detail link unavailable',err);}
}
document.addEventListener('click',function(e){const btn=e.target.closest('[data-download]');if(!btn)return;const card=btn.closest('[data-card]');if(card){e.preventDefault();download(card)}});
})();
/* Shared language-first mobile header. Load once on any PC catalog page. */
(()=>{if(document.querySelector('script[data-nexdo-mobile-navigation]'))return;const s=document.createElement('script');s.src='/assets/mobile-nav.js';s.dataset.nexdoMobileNavigation='1';document.head.appendChild(s)})();

/* Future-generated pages load the shared optional-offer flow as well. */
(()=>{if(document.querySelector('script[src="/assets/download-gate.js"],script[data-nexdo-gateway]'))return;
const s=document.createElement('script');s.src='/assets/download-gate.js';s.defer=true;s.dataset.nexdoGateway='1';document.head.appendChild(s)})();
