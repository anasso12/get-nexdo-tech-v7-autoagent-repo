/* Optional partner display is always skippable; official destination is stored in this tab, not in a redirect URL. */
(()=>{'use strict';
const link=document.getElementById('official-continue');
const name=document.getElementById('locker-app-name');
const state=document.getElementById('locker-status');
const launch=document.getElementById('locker-view-offer');
if(!link||!state||!launch)return;
const locale=['fr','ar'].includes(document.documentElement.lang)?document.documentElement.lang:'en';
const texts={
 en:{continue:'Continue to official source',download:'Continue to official download',store:'Open App Store listing',play:'Play on official website',missing:'No app selected. Return to GET.NEXDO and choose an app.',unavailable:'Partner offer is unavailable. You can still continue to the official source.',ready:'Partner offers are optional; no task, registration or payment is required to access the publisher.'},
 fr:{continue:'Continuer vers la source officielle',download:'Continuer vers le téléchargement officiel',store:'Ouvrir la fiche App Store',play:'Jouer sur le site officiel',missing:'Aucune application sélectionnée. Retournez à GET.NEXDO et choisissez une application.',unavailable:'Offre partenaire indisponible. Vous pouvez accéder à la source officielle.',ready:"L'offre partenaire est facultative. Aucun achat ou inscription n'est nécessaire pour accéder à l'éditeur."},
 ar:{continue:'المتابعة إلى المصدر الرسمي',download:'المتابعة إلى التحميل الرسمي',store:'فتح صفحة App Store',play:'اللعب على الموقع الرسمي',missing:'لم يتم اختيار تطبيق. ارجع إلى GET.NEXDO واختر تطبيقاً.',unavailable:'عرض الشريك غير متاح. يمكنك متابعة الرابط الرسمي دون أي عرض.',ready:'عروض الشركاء اختيارية. لا يشترط إتمام عرض أو تسجيل أو دفع للوصول إلى المطور.'}
};
const t=texts[locale];
function safe(url){
 try{
  const u=new URL(url);
  return u.protocol==='https:'&&!u.username&&!u.password&&u.hostname&&u.hostname!=='get.nexdo.tech'&&!u.hostname.endsWith('.localhost')&&u.hostname!=='localhost';
 }catch{return false}
}
let data=null;
try{data=JSON.parse(sessionStorage.getItem('get.nexdo.download.v1')||'null')}catch{}
if(data && safe(data.url) && typeof data.created==='number' && Date.now()-data.created<24*60*60*1000){
 link.href=data.url;
 link.textContent=data.kind==='mobile'?t.store:data.kind==='game'?(data.url.includes('apps.apple.com')?t.store:t.play):t.download;
 link.removeAttribute('aria-disabled');
 link.hidden=false;
 if(name)name.textContent=String(data.name||'').slice(0,110);
 state.textContent=t.ready;
}else{
 link.hidden=true;
 state.textContent=t.missing;
 if(name)name.textContent='';
}
launch.addEventListener('click',()=>{
 if(typeof window._CJ!=='function'){state.textContent=t.unavailable;return}
 try{window._CJ();state.textContent=t.ready}
 catch{state.textContent=t.unavailable}
});
})();
