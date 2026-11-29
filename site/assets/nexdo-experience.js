/* Global GET.NEXDO experience: accessible persistent theme + reference-image homepage sections. */
(()=>{'use strict';
if(window.__nexdoExperienceReady)return;window.__nexdoExperienceReady=true;
const doc=document.documentElement,lang=['fr','ar'].includes(doc.lang)?doc.lang:'en';
const dict={
en:{light:'Switch to light mode',dark:'Switch to dark mode',all:'All',apps:'Apps',tools:'Tools',offers:'Offers',utilities:'Utilities',featured:'Featured Downloads',view:'View All',download:'Explore',deal:'Discover Premium Tech Deals',offerDesc:'Explore useful apps, tools and optional partner offers.',offerAction:'View Offers',fast:'Fast access',fastDesc:'Find the right tools quickly.',safe:'Official links',safeDesc:'Sources from publishers and stores.',easy:'Easy to use',easyDesc:'Made for mobile and desktop.',explore:'Explore All Downloads'},
fr:{light:'Passer en mode clair',dark:'Passer en mode sombre',all:'Tout',apps:'Applications',tools:'Outils',offers:'Offres',utilities:'Utilitaires',featured:'Téléchargements à découvrir',view:'Tout voir',download:'Découvrir',deal:'Découvrez les offres Tech',offerDesc:'Découvrez des applications, outils et offres partenaires facultatives.',offerAction:'Voir les offres',fast:'Accès rapide',fastDesc:'Trouvez vos outils plus rapidement.',safe:'Liens officiels',safeDesc:'Sources des éditeurs et boutiques.',easy:'Facile à utiliser',easyDesc:'Sur mobile et ordinateur.',explore:'Explorer les téléchargements'},
ar:{light:'التبديل إلى الوضع الفاتح',dark:'التبديل إلى الوضع الداكن',all:'الكل',apps:'التطبيقات',tools:'الأدوات',offers:'العروض',utilities:'الخدمات',featured:'تطبيقات مختارة',view:'عرض الكل',download:'استكشف',deal:'اكتشف أفضل العروض التقنية',offerDesc:'تطبيقات وأدوات وعروض شركاء اختيارية.',offerAction:'عرض العروض',fast:'وصول سريع',fastDesc:'تصفح الأدوات بسرعة وسهولة.',safe:'روابط رسمية',safeDesc:'المصادر الرسمية للمطورين والمتاجر.',easy:'سهل الاستخدام',easyDesc:'مصمم للهاتف والكمبيوتر.',explore:'استكشف جميع التطبيقات'}
};
const t=dict[lang],base=lang==='en'?'':'/'+lang;
const disclosurePath=base+'/disclosure.html';
const partnerOffer='https://hub.hoprly.com/s?p=o0J6y2e3W0TU7Js';
let theme='light';try{const saved=localStorage.getItem('nexdo-theme');if(saved==='dark'||saved==='light')theme=saved;else if(saved==='system')theme=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'}catch{}
function applyTheme(value){theme=value;doc.dataset.theme=value;doc.style.colorScheme=value;const meta=document.querySelector('meta[name="theme-color"]');if(meta)meta.content=value==='light'?'#f7f9fe':'#0a1223';if(toggle){toggle.setAttribute('aria-label',theme==='light'?t.dark:t.light);toggle.title=theme==='light'?t.dark:t.light;toggle.setAttribute('aria-pressed',String(theme==='dark'));}}
let toggle=null;applyTheme(theme);
/* Home-only matched title/description pairs. First frame is static SEO HTML. */
for(const copy of document.querySelectorAll('[data-nexdo-hero-rotation]')){
 if(!/^\/(?:(?:fr|ar)\/)?(?:index\.html)?$/.test(location.pathname))continue;
 const h=copy.querySelector('[data-hero-title]'),p=copy.querySelector('[data-hero-description]');
 let slides,lines;try{slides=JSON.parse(copy.dataset.nexdoHeroRotation);lines=JSON.parse(copy.dataset.heroLines)}catch{continue}
 if(!h||!p||!Array.isArray(slides)||slides.length!==4||!slides.every(s=>Array.isArray(s)&&s.length===2&&s.every(t=>typeof t==='string')))continue;
 if(!Array.isArray(lines)||lines.length!==slides.length||!lines.every((pair,i)=>Array.isArray(pair)&&pair.length===2&&pair.join(' ')===slides[i][0]))continue;
 const interval=3000,media=matchMedia('(prefers-reduced-motion: reduce)');
 let index=0,timer=null,typingFrame=null,paused=media.matches;
 const segmenter=typeof Intl.Segmenter==='function'?new Intl.Segmenter(lang,{granularity:'grapheme'}):null;
 const chars=text=>segmenter?Array.from(segmenter.segment(text),x=>x.segment):Array.from(text);
 const words={en:['Pause rotating headline','Resume rotating headline'],fr:['Mettre le titre en pause','Reprendre le défilement du titre'],ar:['إيقاف تبديل العنوان','استئناف تبديل العنوان']}[lang];
 const control=document.createElement('button');control.type='button';control.className='nexdo-hero-rotation-control';
 const actions=copy.querySelector('.hero-actions')||copy;
 actions.append(control);
 function stopTyping(){
  if(typingFrame!==null)cancelAnimationFrame(typingFrame);
  typingFrame=null;h.removeAttribute('data-hero-typing');
 }
 function show(i){
  stopTyping();index=i;
  h.setAttribute('aria-label',slides[i][0]);
  h.replaceChildren(...lines[i].map((line,n)=>{
   const span=document.createElement('span');span.className='nexdo-hero-line'+(n===1?' nexdo-hero-accent':'');span.textContent=line+(n===0?' ':'');return span;
  }));
  p.textContent=slides[i][1];
 }
 function type(i){
  show(i);
  if(paused||media.matches||document.hidden)return;
  const nodes=[...h.children],parts=lines[i].map(chars),total=parts[0].length+parts[1].length;
  // Finish typing within 1.1s; the remaining portion of each 3s slot stays fully readable.
  const duration=Math.min(1100,Math.max(480,total*22));
  const start=performance.now();
  nodes.forEach(node=>{node.textContent='';node.setAttribute('aria-hidden','true')});
  h.setAttribute('data-hero-typing','1');
  function frame(now){
   const count=Math.min(total,Math.floor((now-start)/duration*total));
   nodes[0].textContent=parts[0].slice(0,count).join('')+(count>=parts[0].length?' ':'');
   nodes[1].textContent=parts[1].slice(0,Math.max(0,count-parts[0].length)).join('');
   nodes[0].classList.toggle('nexdo-hero-caret',count<parts[0].length);
   nodes[1].classList.toggle('nexdo-hero-caret',count>=parts[0].length&&count<total);
   if(count<total)typingFrame=requestAnimationFrame(frame);else show(i);
  }
  typingFrame=requestAnimationFrame(frame);
 }
 function measure(){
  h.style.removeProperty('--nexdo-hero-fit-size');h.style.minHeight='';p.style.minHeight='';
  const current=index,baseSize=parseFloat(getComputedStyle(h).fontSize);
  const available=h.clientWidth;
  let widest=0;
  for(let i=0;i<slides.length;i++){
   show(i);
   for(const line of h.children){
    const range=document.createRange();range.selectNodeContents(line);
    widest=Math.max(widest,range.getBoundingClientRect().width);
   }
  }
  if(available>0&&widest>available){
   h.style.setProperty('--nexdo-hero-fit-size',Math.floor(baseSize*(available-3)/widest*10)/10+'px');
  }
  let hh=0,ph=0;
  for(let i=0;i<slides.length;i++){show(i);hh=Math.max(hh,h.getBoundingClientRect().height);ph=Math.max(ph,p.getBoundingClientRect().height);}
  show(current);h.style.minHeight=Math.ceil(hh)+'px';p.style.minHeight=Math.ceil(ph)+'px';
 }
 function schedule(){
  if(timer!==null)clearInterval(timer);timer=null;
  control.textContent=paused?'▶':'Ⅱ';control.setAttribute('aria-label',words[paused?1:0]);control.title=words[paused?1:0];
  if(paused||document.hidden){show(index);return;}
  timer=setInterval(()=>type((index+1)%slides.length),interval);
 }
 control.addEventListener('click',()=>{paused=!paused;schedule();});
 document.addEventListener('visibilitychange',schedule);
 media.addEventListener?.('change',event=>{paused=event.matches;schedule();});
 window.addEventListener('resize',measure,{passive:true});
 document.fonts?.ready.then(measure);
 measure();type(0);schedule();
}

/* Preserve the announcement copy verbatim; animate only its presentation. */
for(const bar of document.querySelectorAll('.announce')){
 if(bar.querySelector('.nexdo-announce-copy'))continue;
 const span=document.createElement('span');span.className='nexdo-announce-copy';
 while(bar.firstChild)span.append(bar.firstChild);
 bar.append(span);
}

const language=document.querySelector('.site-lang-dropdown');
if(language){
 toggle=document.createElement('button');toggle.type='button';toggle.className='nexdo-theme-toggle';
 toggle.innerHTML='<svg class="theme-sun" aria-hidden="true" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg><svg class="theme-moon" aria-hidden="true" viewBox="0 0 24 24"><path d="M20.5 14A8.5 8.5 0 0 1 10 3.5 8.7 8.7 0 1 0 20.5 14Z"/></svg>';
 language.after(toggle);toggle.addEventListener('click',()=>{const next=theme==='light'?'dark':'light';try{localStorage.setItem('nexdo-theme',next)}catch{}applyTheme(next)});applyTheme(theme);
}

/* Compact PC cards; real supplied media and original gateway metadata remain intact. */
function compactPc(){
 const label=lang==='fr'?'Télécharger':lang==='ar'?'تحميل':'Download';
 for(const card of document.querySelectorAll('.flip-card[data-card]:not([data-compact-ready])')){
  const front=card.querySelector('.front'),picture=front?.querySelector('.front-preview img'),heading=front?.querySelector('h3'),link=front?.querySelector('.app-detail-link[href]'),download=card.querySelector('.unlock-action[data-download]');
  if(!picture||!heading||!link||!download)continue;
  const surface=document.createElement('div');surface.className='nexdo-app-glass';
  const artwork=document.createElement('a');artwork.className='nexdo-app-art';artwork.href=link.href;artwork.setAttribute('aria-label',heading.textContent.trim());artwork.append(picture.cloneNode(true));
  const info=document.createElement('div');info.className='nexdo-app-copy';
  const name=document.createElement('a');name.className='nexdo-app-name';name.href=link.href;name.textContent=heading.textContent.trim();
  const desc=document.createElement('p');desc.className='nexdo-app-summary';desc.textContent=front.querySelector('.card-info p')?.textContent||'';
  const button=document.createElement('button');button.type='button';button.className='nexdo-app-download';button.dataset.download=download.dataset.download;button.textContent='↓ '+label;button.setAttribute('aria-label',label+' '+name.textContent);
  info.append(name,desc,button);surface.append(artwork,info);
  const official=card.querySelector('.back-link[href]');if(official){const source=official.cloneNode(true);source.className='back-link nexdo-hidden-source';source.tabIndex=-1;source.setAttribute('aria-hidden','true');surface.append(source);}
  card.replaceChildren(surface);card.dataset.compactReady='1';
 }
}
/* Legacy compact renderer disabled: unified brand-flip-cards.js handles all app cards. */
/* Keep a short genuine app description visible on mobile and games glass cards. */
for(const card of document.querySelectorAll('.v-card')){
 const intro=card.querySelector('.v-card-intro'),summary=card.querySelector(':scope > .v-summary');
 if(intro&&summary&&!intro.querySelector('.nexdo-v-short')){
  const short=document.createElement('p');short.className='nexdo-v-short';
  short.textContent=summary.textContent.trim();intro.append(short);
 }
}
// Keep verification ahead of the guide in mobile reading and keyboard order.
const detailLayout=document.querySelector('main .nexdo-detail-layout');
const detailSide=detailLayout?.querySelector(':scope > .nexdo-detail-side-column');
const verification=detailSide?.querySelector(':scope > .detail-aside');
if(verification){
 const compactLayout=matchMedia('(max-width: 960px)');
 const placeVerification=()=>{
  if(compactLayout.matches)detailLayout.prepend(verification);
  else detailSide.prepend(verification);
 };
 placeVerification();
 compactLayout.addEventListener('change',placeVerification);
}
const isHome=/^\/(?:(?:fr|ar)\/)?(?:index\.html)?$/.test(location.pathname);
const directory=document.querySelector('.nexdo-category-shell');
if(!isHome&&!directory)return;
const hero=document.querySelector('main .hero');if((isHome&&!hero)||document.querySelector('.nexdo-showcase'))return;
const section=document.createElement('section');section.className='wrap nexdo-showcase';section.setAttribute('aria-label',t.featured);
let links=[];try{links=JSON.parse(document.getElementById('nexdo-latest-data')?.textContent||'[]')}catch{}
function el(tag,cls,text){const node=document.createElement(tag);if(cls)node.className=cls;if(text!=null)node.textContent=text;return node}
const heading=el('div','nexdo-showcase-head'),h2=el('h2',null,t.featured),all=el('a',null,t.view+' →');all.href=isHome?'#library':base+'/#library';const intro=el('div','nexdo-featured-intro');
const subtitles={en:'Discover the latest published PC software, mobile apps and games.',fr:'Découvrez les derniers logiciels PC, applications mobiles et jeux publiés.',ar:'اكتشف أحدث برامج الكمبيوتر وتطبيقات الهاتف والألعاب المنشورة.'};
intro.append(h2,el('p','nexdo-featured-subtitle',subtitles[lang]));heading.append(intro,all);
const grid=el('div','nexdo-featured-grid nexdo-featured-rails');
const categories=[
 ['pc',{en:'PC Software',fr:'Logiciels PC',ar:'برامج الكمبيوتر'},base+'/latest/'],
 ['mobile',{en:'Mobile Apps',fr:'Applications mobiles',ar:'تطبيقات الهاتف'},base+'/mobile/'],
 ['games',{en:'Games',fr:'Jeux',ar:'الألعاب'},base+'/games/'],
 ['wordpress-plugins',{en:'WordPress Plugins',fr:'Extensions WordPress',ar:'إضافات ووردبريس'},base+'/wordpress-plugins/'],
 ['ai-tools',{en:'AI Tools',fr:'Outils IA',ar:'أدوات الذكاء الاصطناعي'},base+'/ai-tools/'],
 ['mcp',{en:'MCP Servers',fr:'Serveurs MCP',ar:'خوادم MCP'},base+'/mcp/'],
 ['browser-extensions',{en:'Browser Extensions',fr:'Extensions navigateur',ar:'إضافات المتصفح'},base+'/browser-extensions/'],
 ['tv-apps',{en:'TV Apps',fr:'Applications TV',ar:'تطبيقات التلفاز'},base+'/tv-apps/']
];
const motionWords={en:['Pause animation','Resume animation'],fr:['Mettre en pause','Reprendre l’animation'],ar:['إيقاف الحركة','استئناف الحركة']}[lang];
const motion=el('button','nexdo-featured-motion-toggle',motionWords[0]);motion.type='button';motion.setAttribute('aria-pressed','false');
motion.addEventListener('click',()=>{const paused=grid.classList.toggle('is-paused');motion.textContent=motionWords[paused?1:0];motion.setAttribute('aria-pressed',String(paused))});
heading.append(motion);
function featuredLink(app,duplicate){
 const a=el('a','nexdo-featured-card nexdo-featured-direct');a.href=app.href;a.setAttribute('aria-label',app.name+' — '+t.download);if(duplicate)a.tabIndex=-1;
 const icon=el('img','nexdo-featured-image');icon.src=app.image;icon.alt='';icon.width=96;icon.height=96;icon.loading='lazy';icon.decoding='async';icon.draggable=false;icon.addEventListener('error',()=>{icon.hidden=true;},{once:true});
 const copy=el('span','nexdo-featured-copy');copy.append(el('strong',null,app.name));
 const rate=el('span','nexdo-app-rating');const value=app.rating;
 const missing={en:'Rating unavailable',fr:'Note indisponible',ar:'التقييم غير متاح'}[lang];
 const source=({mozilla:'Mozilla Add-ons',wordpress:'WordPress.org',google_play:'Google Play (US)'})[value?.source]||{en:'US App Store rating',fr:'Note App Store US',ar:'تقييم متجر App Store الأمريكي'}[lang];
 const github=value?.kind==='github';
 const star=el('span','nexdo-rating-star',value?'★':'☆');star.setAttribute('aria-hidden','true');
 rate.append(star,el('span','nexdo-rating-value',github?Number(value.stars).toLocaleString(lang)+' GitHub Stars':value?Number(value.score).toFixed(1)+'/5 · '+Number(value.count).toLocaleString(lang):'—'));
 rate.title=github?({en:'GitHub stars — community interest, not user ratings',fr:'Étoiles GitHub — intérêt communautaire, pas une note',ar:'نجوم GitHub — اهتمام المجتمع وليست تقييما'}[lang]):value?source+' · '+value.count+' · '+value.checked_at.slice(0,10):missing;rate.setAttribute('aria-label',rate.title);
 a.append(icon,copy,rate);return a;
}
/* Native scroll is the single source of truth for autoplay and manual navigation. */
function bindFeaturedRail(rail,track,kind,short){
 const reduced=matchMedia('(prefers-reduced-motion: reduce)');
 const dir=kind==='mobile'?-1:1;
 let inView=false,drag=null,held=false,until=0,suppress=0,frame=0,last=0,position=0,initialized=false;
 const width=()=>track.firstElementChild?.getBoundingClientRect().width||0;
 const pause=(ms=4500)=>{until=performance.now()+ms;position=rail.scrollLeft};
 const stop=()=>{if(frame)cancelAnimationFrame(frame);frame=0;last=0};
 function tick(now){
  frame=0;
  if(!inView||document.hidden||reduced.matches||short){last=0;return}
  const cycle=width();
  if(cycle>rail.clientWidth){
   if(!initialized){position=dir<0?cycle:0;rail.scrollLeft=position;initialized=true}
   if(!held&&!drag&&!grid.classList.contains('is-paused')&&!rail.querySelector(':focus-visible')&&now>=until){
    const dt=last?Math.min(50,now-last):0;
    // Keep fractional motion even on browsers that round scrollLeft.
    if(Math.abs(rail.scrollLeft-position)>2)position=rail.scrollLeft;
    position+=dir*dt*(kind==='games'?.024:.022);
    if(position>=cycle)position-=cycle;
    if(position<0)position+=cycle;
    rail.scrollLeft=position;
   }else position=rail.scrollLeft;
  }
  last=now;frame=requestAnimationFrame(tick);
 }
 const start=()=>{if(!frame&&inView&&!document.hidden&&!reduced.matches&&!short)frame=requestAnimationFrame(tick)};
 if('IntersectionObserver' in window){const observer=new IntersectionObserver(entries=>{inView=entries.some(e=>e.isIntersecting);if(inView)start();else stop()});observer.observe(rail)}else{inView=true;start()}
 document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();else start()});
 reduced.addEventListener?.('change',()=>{if(reduced.matches)stop();else{pause(0);start()}});
 rail.addEventListener('pointerdown',e=>{
  if(e.pointerType==='mouse'&&e.button!==0)return;
  held=true;pause();
  if(e.pointerType==='mouse')drag={id:e.pointerId,x:e.clientX,left:rail.scrollLeft,moved:false};
 });
 rail.addEventListener('pointermove',e=>{
  if(!drag||drag.id!==e.pointerId)return;
  const delta=e.clientX-drag.x;
  if(!drag.moved&&Math.abs(delta)>6){drag.moved=true;rail.setPointerCapture?.(e.pointerId);rail.classList.add('is-dragging')}
  if(drag.moved){e.preventDefault();rail.scrollLeft=drag.left-delta;pause()}
 });
 function release(){if(drag?.moved)suppress=performance.now()+400;drag=null;held=false;rail.classList.remove('is-dragging');pause()}
 rail.addEventListener('pointerup',release);rail.addEventListener('pointercancel',release);rail.addEventListener('lostpointercapture',release);
 window.addEventListener('pointerup',()=>{if(held)release()});
 let touch=null;
 rail.addEventListener('touchstart',e=>{const t=e.touches[0];touch=t?{x:t.clientX,y:t.clientY}:null;held=true;pause()},{passive:true});
 rail.addEventListener('touchmove',e=>{const t=e.touches[0];if(touch&&t&&Math.abs(t.clientX-touch.x)>8&&Math.abs(t.clientX-touch.x)>Math.abs(t.clientY-touch.y)){suppress=performance.now()+500;pause()}},{passive:true});
 const touchEnd=()=>{touch=null;release()};rail.addEventListener('touchend',touchEnd,{passive:true});rail.addEventListener('touchcancel',touchEnd,{passive:true});
 rail.addEventListener('wheel',()=>pause(),{passive:true});
 rail.addEventListener('scroll',()=>{if(held||performance.now()<until){position=rail.scrollLeft;if(!held)until=performance.now()+4500}},{passive:true});
 rail.addEventListener('dragstart',e=>e.preventDefault());
 rail.addEventListener('click',e=>{if(performance.now()<suppress){e.preventDefault();e.stopImmediatePropagation()}},true);
 rail.addEventListener('focusin',()=>pause());
 rail.addEventListener('focusout',()=>pause());
}
for(const [kind,names,url] of categories){
 const apps=links.filter(a=>(a.category||(/\/mobile\/apps\//.test(a.href)?'mobile':/\/games\/apps\//.test(a.href)?'games':'pc'))===kind);
 if(!apps.length)continue;
 const row=el('section','nexdo-featured-row');row.dataset.category=kind;
 const head=el('div','nexdo-featured-row-head');const title=el('h3',null,names[lang]);const view=el('a',null,t.view+' →');view.href=url;head.append(title,view);
 const rail=el('div','nexdo-featured-rail');rail.setAttribute('aria-label',names[lang]);rail.setAttribute('role','group');
 const track=el('div','nexdo-featured-track');
 if(apps.length<8)row.classList.add('is-short');
 for(let copy=0;copy<2;copy++){
  const group=el('div','nexdo-featured-loop');if(copy)group.setAttribute('aria-hidden','true');
  for(const app of apps)group.append(featuredLink(app,!!copy));
  track.append(group);
 }
 rail.append(track);row.append(head,rail);grid.append(row);
 bindFeaturedRail(rail,track,kind,apps.length<8);
}
if(!isHome){
 if(!links.length)return;
 section.classList.add('nexdo-aura-showcase','nexdo-category-featured');
 section.append(heading,grid);
 const pager=directory.nextElementSibling?.matches('.nexdo-directory-pagination')?directory.nextElementSibling:null;
 (pager||directory).after(section);
 return;
}
const banner=el('div','nexdo-offer-banner'),copy=el('div'),title=el('strong',null,'🎁  '+t.deal),description=el('p',null,t.offerDesc),offer=el('a',null,t.offerAction+' →');
offer.href=disclosurePath;
// The disclosure is an internal page; never open a partner tab for navigation.
copy.append(title,description);banner.append(copy,offer);
const explore=el('a','nexdo-explore-all','↓  '+t.explore+' →');explore.href='#library';
// Keep the static marquee immediately after the hero, before every dynamic section.
const marquee=hero.nextElementSibling?.matches('.nexdo-platform-marquee')?hero.nextElementSibling:document.querySelector('.nexdo-platform-marquee');
if(marquee&&hero.nextElementSibling!==marquee)hero.after(marquee);
banner.classList.add('nexdo-deal-banner');
const art=el('div','nexdo-deal-backgrounds');
art.setAttribute('aria-hidden','true');
for(const design of ['gift','chip','rings']){
 art.append(el('span','nexdo-deal-slide nexdo-deal-slide--'+design));
}
banner.prepend(art);
const metrics=document.querySelector('main .metrics');
if(metrics){
 metrics.classList.add('nexdo-aura-metrics','nexdo-counter-strip','nexdo-signal-strip');
 const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
 const counters=[];
 for(const [i,item] of [...metrics.querySelectorAll('.metric')].entries()){
  const goal=item.dataset.metricKind==='future-goal';
  const match=goal?null:item.textContent.trim().match(/^(\d+)\s*(.*)$/);
  if(!goal&&!match)continue;
  const digits=goal?'8':match[1],label=goal?item.querySelector('.metric-label').textContent:match[2];
  const accessible=goal?item.querySelector('strong').getAttribute('aria-label'):digits;
  item.style.setProperty('--signal-index',i);
  const number=el('strong','nexdo-split-number');number.setAttribute('aria-label',accessible);
  const visual=el('span','nexdo-digit-group');visual.setAttribute('aria-hidden','true');
  if(goal)visual.append(el('span','nexdo-digit-affix','+'));
  const reels=[];
  for(const [index,digit] of [...digits].entries()){
   const slot=el('span','nexdo-digit-slot'),reel=el('span','nexdo-digit-reel');
   const target=20+Number(digit);
   for(let n=0;n<=target;n++)reel.append(el('span','nexdo-digit',String(n%10)));
   reel.style.transform='translateY(-'+(target*100/(target+1))+'%)';
   slot.append(reel);visual.append(slot);reels.push({reel,target,length:target+1,index});
  }
  if(goal)visual.append(el('span','nexdo-digit-affix','M'));
  number.append(visual);
  const copy=el('span','metric-label',label);
  if(goal){
   const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');svg.setAttribute('class','nexdo-signal-download');svg.innerHTML='<path d="M12 3v13m-5-5 5 5 5-5M4 20h16"/>';
   const value=el('span','nexdo-signal-value');value.append(svg,number);item.replaceChildren(value,copy);
  }else item.replaceChildren(number,copy);
  counters.push(reels);
 }
 const roll=()=>{
  metrics.classList.add('is-in-view');
  if(reduced)return;
  for(const reels of counters)for(const {reel} of reels){reel.style.transition='none';reel.style.transform='translateY(0)'}
  requestAnimationFrame(()=>requestAnimationFrame(()=>{for(const reels of counters)for(const {reel,target,length,index} of reels){
   reel.style.transition='transform '+(1.15+index*.18)+'s cubic-bezier(.15,.72,.15,1)';
   reel.style.transform='translateY(-'+(target*100/length)+'%)';
  }}));
 };
 if(!reduced&&'IntersectionObserver' in window){const observer=new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting)){roll();observer.disconnect()}},{threshold:.12});observer.observe(metrics)}else roll();
}
section.classList.add('nexdo-aura-showcase');
section.append(banner,heading,grid,explore);
(marquee||hero).insertAdjacentElement('afterend',section);
})();
