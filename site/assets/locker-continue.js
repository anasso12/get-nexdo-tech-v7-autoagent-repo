/* Auto-open partner content in a separate tab; downloads continue in the original.
   If popups are blocked: one official Continue button, never two competing CTAs. */
(()=>{'use strict';
const official=document.getElementById('official-continue');
const title=document.getElementById('locker-app-name');
const status=document.getElementById('locker-status');
if(!official||!status)return;
const lang=['fr','ar'].includes(document.documentElement.lang)?document.documentElement.lang:'en';
const msg={
 en:{pc:'Continue official download',mobile:'Open App Store',game:'Play or download from official source',
  popup:'Your official download or app page is opening in the original tab. This partner offer is optional; you may close this tab.',
  fallback:'Your browser blocked the new tab. Use the button to continue to the official app or game without completing an offer.',
  missing:'No app selected. Return to GET.NEXDO and choose an app.',
  unavailable:'Partner panel unavailable. The official source remains accessible.'},
 fr:{pc:'Continuer le téléchargement officiel',mobile:'Ouvrir l’App Store',game:'Jouer ou télécharger depuis la source officielle',
  popup:'Votre téléchargement ou page officielle s’ouvre dans l’onglet initial. Cette offre est facultative et vous pouvez fermer cet onglet.',
  fallback:'Votre navigateur a bloqué le nouvel onglet. Utilisez le bouton pour ouvrir la source officielle sans offre obligatoire.',
  missing:'Aucune application sélectionnée. Revenez à GET.NEXDO.',
  unavailable:'Le panneau partenaire est indisponible. La source officielle reste accessible.'},
 ar:{pc:'متابعة التحميل الرسمي',mobile:'فتح App Store',game:'اللعب أو التحميل من المصدر الرسمي',
  popup:'يُفتح التحميل أو المصدر الرسمي في التبويب الأصلي. عرض الشريك اختياري ويمكن إغلاق هذا التبويب.',
  fallback:'المتصفح منع فتح تبويب جديد. استخدم الزر للانتقال إلى المصدر الرسمي دون إتمام أي عرض.',
  missing:'لم يتم اختيار تطبيق. ارجع إلى GET.NEXDO.',
  unavailable:'عرض الشريك غير متاح. يظل المصدر الرسمي متوفراً.'}
}[lang];
function valid(url){
 try{
  const u=new URL(url);const h=u.hostname.toLowerCase();
  return u.protocol==='https:'&&!u.username&&!u.password&&h!=='nexdo.tech'&&h!=='get.nexdo.tech'&&h!=='localhost'&&h!=='127.0.0.1'&&!h.endsWith('.local')&&!h.endsWith('.internal')&&!h.endsWith('.localhost');
 }catch{return false}
}
let data;
try{data=JSON.parse(sessionStorage.getItem('get.nexdo.download.v1')||'null')}catch{data=null}
if(!data||!valid(data.url)||typeof data.created!=='number'||Date.now()-data.created>86400000){
 official.hidden=true;if(title)title.textContent='';
 status.textContent=msg.missing;return;
}
if(title)title.textContent=String(data.name||'').slice(0,110);
if(data.popupMode===true){
 official.hidden=true;
 status.textContent=msg.popup;
}else{
 official.href=data.url;
 official.textContent=msg[data.kind]||msg.pc;
 official.hidden=false;
 status.textContent=msg.fallback;
}
// Best effort: browsers may restrict third-party modal invocation on load.
function launch(){
 if(typeof window._CJ!=='function')return false;
 try{window._CJ();return true}catch{return false}
}
function autoLaunch(){
 if(!launch())status.textContent=(data.popupMode===true?msg.popup+' ':'')+msg.unavailable;
}
if(document.readyState==='complete')autoLaunch();
else window.addEventListener('load',autoLaunch,{once:true});
})();