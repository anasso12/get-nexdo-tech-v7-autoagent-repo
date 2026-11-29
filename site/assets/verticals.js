/* Local-only search and platform filtering: no analytics, no external requests. */
(()=>{'use strict';
const input=document.getElementById('v-search');
const select=document.getElementById('v-filter');
const grid=document.getElementById('v-grid');
const empty=document.getElementById('v-empty');
if(!input||!select||!grid)return;
function update(){
  const q=input.value.trim().toLocaleLowerCase(),platform=select.value;
  if(platform.startsWith('go:')){location.assign(platform.slice(3));return;}
  let visible=0;
  for(const card of grid.querySelectorAll('.v-card')){
    const match=platform==='all'||platform==='group:all'||(platform.startsWith('group:')?(card.dataset.gamePlatforms||'').split(' ').includes(platform.slice(6)):platform.startsWith('cat:')?card.dataset.filterCategory===platform.slice(4):card.hasAttribute('data-filter-platforms')?card.dataset.filterPlatforms.split('|').includes(platform):card.dataset.platform===platform);
    const ok=match&&(!q||(card.dataset.find||'').includes(q));
    card.hidden=!ok;if(ok)visible++;
  }
  if(empty)empty.hidden=visible>0;
}
input.addEventListener('input',update);
select.addEventListener('change',update);
update();
})();
/* Shared language-first mobile header. Load once on any PC catalog page. */
(()=>{if(document.querySelector('script[data-nexdo-mobile-navigation],script[data-nexdo-critical-ui],script[src="/assets/mobile-nav.js"]'))return;const s=document.createElement('script');s.src='/assets/mobile-nav.js';s.dataset.nexdoMobileNavigation='1';document.head.appendChild(s)})();

/* Future-generated pages load the shared optional-offer flow as well. */
(()=>{if(document.querySelector('script[src="/assets/download-gate.js"],script[data-nexdo-gateway]'))return;
const s=document.createElement('script');s.src='/assets/download-gate.js';s.defer=true;s.dataset.nexdoGateway='1';document.head.appendChild(s)})();
