/* GET.NEXDO — desktop pointer-hover / mobile tap flip cards.
 * Official download links and keyboard accessibility are preserved.
 */
(()=>{'use strict';
if(window.__nexdoBrandFlip)return;window.__nexdoBrandFlip=true;
const locale=document.documentElement.lang?.slice(0,2)||'en';
const lang={
 en:{download:'Download',back:'Return to app',show:'Show download for',image:'Official app artwork'},
 fr:{download:'Télécharger',back:"Revenir à l’application",show:'Afficher le téléchargement de',image:"Visuel officiel de l’application"},
 ar:{download:'تحميل',back:'العودة للتطبيق',show:'عرض تحميل',image:'الشعار الرسمي للتطبيق'}
}[locale]||{download:'Download',back:'Return to app',show:'Show download for',image:'Official app artwork'};
function el(tag,klass,content){
 const v=document.createElement(tag);if(klass)v.className=klass;if(content!==undefined)v.textContent=content;return v;
}
function brandArt(original){
 const image=original?.cloneNode(true)||document.createElement('img');
 image.removeAttribute('onerror');image.removeAttribute('data-fallback');
 image.className='nexdo-brand-img';image.loading='lazy';image.decoding='async';image.draggable=false;
 image.setAttribute('alt',lang.image);
 image.addEventListener('error',()=>{image.classList.add('nexdo-brand-missing');}, {once:true});
 return image;
}
/* For legacy PC catalog entries, use the icon served for the verified official
   publisher website rather than an unrelated screenshot of a download page.
   Repository-readme brand logos already resolved to raw.githubusercontent.com
   remain untouched. Never treat GitHub/SourceForge favicon as an app logo. */
function publisherArtwork(picture,official){
 const src=picture?.getAttribute('src')||'';
 if(/raw\.githubusercontent\.com|user-images\.githubusercontent\.com/i.test(src))return picture;
 if(!official?.href)return picture;
 let host='';
 try{const url=new URL(official.href,location.href);if(url.protocol!=='https:')return picture;host=url.hostname.toLowerCase();}catch{return picture}
 if(!host||/(^|\.)(github\.com|githubusercontent\.com|sourceforge\.net|gitlab\.com|bitbucket\.org|itch\.io)$/.test(host))return picture;
 const image=picture.cloneNode(true);
 image.src='https://www.google.com/s2/favicons?domain='+encodeURIComponent(host)+'&sz=256';
 image.alt='Publisher website brand icon';
 image.removeAttribute('data-fallback');
 return image;
}
function shortDescription(value){
 return String(value||'').replace(/\s+/g,' ').trim().slice(0,190);
}
function addBackDescription(face,value){
 const desc=shortDescription(value);
 if(desc){const p=el('p','nexdo-flip-description',desc);face.append(p);}
}
function makeFace(img,name,which){
 const face=el('div','nexdo-flip-face nexdo-flip-'+which);
 const media=el('div','nexdo-flip-image');media.append(img);
 const veil=el('div','nexdo-flip-veil');
 face.append(media,veil);
 if(which==='front')face.append(el('span','nexdo-flip-title',name));
 return face;
}
function setFlip(card,value){
 const was=card.classList.contains('nexdo-is-flipped');
 card.classList.toggle('nexdo-is-flipped',value);
 card.setAttribute('aria-pressed',String(value));
 card.setAttribute('aria-label',(value?lang.back:lang.show)+' '+(card.dataset.appTitle||''));
 if(was!==value)card.dispatchEvent(new CustomEvent('nexdo:flip',{bubbles:false,detail:{flipped:value}}));
}
const finePointer=window.matchMedia('(hover: hover) and (pointer: fine)');
function bind(card,name){
 card.dataset.appTitle=name;card.classList.add('nexdo-brand-flip');
 card.tabIndex=0;card.setAttribute('role','button');card.setAttribute('aria-pressed','false');
 card.setAttribute('aria-label',lang.show+' '+name);
 card.addEventListener('pointerenter',event=>{
  if(finePointer.matches && event.pointerType==='mouse' && !event.buttons && !card.closest('.home-category-track.is-dragging'))setFlip(card,true);
 });
 card.addEventListener('pointerleave',event=>{
  if(finePointer.matches && event.pointerType==='mouse')setFlip(card,false);
 });
 card.addEventListener('click',event=>{
  if(event.target.closest('a,button'))return;
  if(!finePointer.matches)setFlip(card,!card.classList.contains('nexdo-is-flipped'));
 });
 card.addEventListener('keydown',event=>{
  if(event.target!==card||!['Enter',' '].includes(event.key))return;
  event.preventDefault();setFlip(card,!card.classList.contains('nexdo-is-flipped'));
 });
}
function catalogTile(card,name,artwork,href,rating){
 const link=el('a','nexdo-directory-tile');link.href=href;
 const image=brandArt(artwork);image.alt='';link.append(image,el('strong','nexdo-directory-name',name));
 if(rating)link.append(rating);
 card.replaceChildren(link);card.dataset.brandFlip='1';card.classList.add('nexdo-directory-card');
}
function buildPC(card){
 if(card.dataset.brandFlip==='1')return;
 const front=card.querySelector('.front'),picture=front?.querySelector('.front-preview img');
 const heading=front?.querySelector('h3'),action=card.querySelector('.unlock-action[data-download]');
 if(!picture||!heading||!action)return;
 const path=front.querySelector('.app-detail-link[href]');
 if(!path?.href)return;
 const name=heading.textContent.trim();
 const official=card.querySelector('a.back-link[href]');
 const detail=path;
 const shell=el('div','nexdo-flip-shell');
 const artwork=publisherArtwork(picture,official);
 const rating=card.querySelector('[data-nexdo-rating]')?.cloneNode(true);
 if(card.closest('.nexdo-category-page')){catalogTile(card,name,artwork,path.href,rating);return}
 const fore=makeFace(brandArt(artwork),name,'front');
 const back=makeFace(brandArt(artwork),name,'back');
 if(rating){fore.append(rating);back.append(rating.cloneNode(true))}
 addBackDescription(back,front.querySelector('.card-info p')?.textContent);
 const button=el('a','nexdo-flip-download','↓ '+lang.download);
 button.href=detail.href;
 button.setAttribute('aria-label',lang.download+' '+name);
 back.append(button);
 if(detail){const link=detail.cloneNode(true);link.className='nexdo-brand-detail';link.textContent='ⓘ';link.setAttribute('aria-label',name+' details');back.append(link);}
 if(official){const link=official.cloneNode(true);link.className='back-link nexdo-hidden-source';link.tabIndex=-1;link.setAttribute('aria-hidden','true');back.append(link);}
 shell.append(fore,back);card.replaceChildren(shell);
 card.dataset.brandFlip='1';card.classList.remove('flipped');card.dataset.compactReady='1';bind(card,name);
}
function buildVertical(card){
 if(card.dataset.brandFlip==='1')return;
 const title=card.querySelector('.v-card h2 a, h2 a');
 const artwork=card.querySelector('.v-image img');
 const download=card.querySelector('.v-actions .v-btn[href]');
 if(!title||!artwork||!download||!title.href)return;
 const name=title.textContent.trim(),shell=el('div','nexdo-flip-shell');
 const rating=card.querySelector('[data-nexdo-rating]')?.cloneNode(true);
 if(card.closest('.nexdo-category-page')){catalogTile(card,name,artwork,title.href,rating);return}
 const fore=makeFace(brandArt(artwork),name,'front');
 const back=makeFace(brandArt(artwork),name,'back');
 if(rating){fore.append(rating);back.append(rating.cloneNode(true))}
 addBackDescription(back,card.querySelector('.v-summary')?.textContent||card.querySelector('.nexdo-v-short')?.textContent);
 const a=el('a','v-btn nexdo-flip-download','↓ '+lang.download);a.href=title.href;
 a.setAttribute('aria-label',lang.download+' '+name);
 back.append(a);
 const details=title.cloneNode(true);details.className='nexdo-brand-detail';details.textContent='ⓘ';details.setAttribute('aria-label',name+' details');back.append(details);
 shell.append(fore,back);card.replaceChildren(shell);card.dataset.brandFlip='1';bind(card,name);
}
function enhance(){
 document.querySelectorAll('.flip-card[data-card]').forEach(buildPC);
 document.querySelectorAll('.v-card').forEach(buildVertical);
 const featured=document.querySelectorAll('.nexdo-featured-card:not(.nexdo-featured-direct):not([data-brand-flip])');
 for(const card of featured){
  const image=card.querySelector('img'),name=card.querySelector('strong')?.textContent;
  if(!image||!name)continue;
  const href=card.href;
  const shell=el('div','nexdo-flip-shell');
  const fore=makeFace(brandArt(image),name,'front');
  const back=makeFace(brandArt(image),name,'back');
  addBackDescription(back,card.querySelector('.nexdo-featured-copy span')?.textContent);
  const link=el('a','nexdo-flip-download','↓ '+lang.download);link.href=href;back.append(link);
  shell.append(fore,back);
  const wrapper=el('div','nexdo-brand-featured');
  wrapper.append(shell);card.replaceWith(wrapper);bind(wrapper,name);
  wrapper.dataset.brandFlip='1';
 }
}
enhance();
let scheduled=false;
const observer=new MutationObserver(records=>{
 if(!records.some(x=>x.addedNodes.length))return;
 if(scheduled)return;scheduled=true;
 queueMicrotask(()=>{scheduled=false;enhance();});
});
observer.observe(document.body,{childList:true,subtree:true});
})();