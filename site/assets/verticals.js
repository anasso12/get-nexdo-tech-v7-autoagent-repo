/* Local-only search and platform filtering: no analytics, no external requests. */
(()=>{'use strict';
const input=document.getElementById('v-search');
const select=document.getElementById('v-filter');
const grid=document.getElementById('v-grid');
const empty=document.getElementById('v-empty');
if(!input||!select||!grid)return;
let gameGroup='all';
function update(){
  const q=input.value.trim().toLocaleLowerCase();
  const platform=select.value;
  let visible=0;
  for(const card of grid.querySelectorAll('.v-card')){
    const ok=(gameGroup==='all'||(card.dataset.gamePlatforms||'').split(' ').includes(gameGroup))&&(platform==='all'||card.dataset.platform===platform)&&(!q||(card.dataset.find||'').includes(q));
    card.hidden=!ok;
    if(ok)visible++;
  }
  if(empty)empty.hidden=visible>0;
}
document.querySelectorAll('[data-game-group]').forEach(b=>b.addEventListener('click',()=>{gameGroup=b.dataset.gameGroup;select.value='all';document.querySelectorAll('[data-game-group]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));update()}));
input.addEventListener('input',update);
select.addEventListener('change',update);
update();
})();
/* Shared language-first mobile header. Load once on any PC catalog page. */
(()=>{if(document.querySelector('script[data-nexdo-mobile-navigation],script[data-nexdo-critical-ui],script[src="/assets/mobile-nav.js"]'))return;const s=document.createElement('script');s.src='/assets/mobile-nav.js';s.dataset.nexdoMobileNavigation='1';document.head.appendChild(s)})();

/* Future-generated pages load the shared optional-offer flow as well. */
(()=>{if(document.querySelector('script[src="/assets/download-gate.js"],script[data-nexdo-gateway]'))return;
const s=document.createElement('script');s.src='/assets/download-gate.js';s.defer=true;s.dataset.nexdoGateway='1';document.head.appendChild(s)})();
