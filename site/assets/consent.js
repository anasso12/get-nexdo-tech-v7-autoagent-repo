(()=>{'use strict';
const key='nexdo-cookie-consent-v1',lang=document.documentElement.lang.slice(0,2);
const t=({en:['Cookie preferences','Allow optional measurement and marketing tags? Essential features work without them.','Allow optional','Reject optional'],fr:['Préférences de cookies','Autoriser les balises facultatives de mesure et marketing ? Le site fonctionne sans elles.','Autoriser','Refuser'],ar:['تفضيلات الكوكيز','هل تسمح بوسوم القياس والتسويق الاختيارية؟ يعمل الموقع دونها.','السماح','الرفض']})[lang]||['Cookie preferences','Allow optional tags?','Allow optional','Reject optional'];
let choice=null;try{choice=localStorage.getItem(key)}catch{}
function activate(){for(const old of document.querySelectorAll('script[data-nexdo-consent-tag]')){if(old.dataset.loaded)continue;old.dataset.loaded='1';const s=document.createElement('script');s.async=true;if(old.hasAttribute('src'))s.src=old.src;else if(old.dataset.nexdoMetaPixel)s.textContent=old.textContent;else continue;document.head.append(s)}}
if(choice==='allow')activate();
document.querySelectorAll('[data-nexdo-year]').forEach(x=>x.textContent='© '+new Date().getFullYear()+' NEXDO.TECH');
const panel=document.createElement('section');panel.className='nexdo-cookie-panel';panel.hidden=true;panel.setAttribute('role','region');panel.setAttribute('aria-label',t[0]);
const title=document.createElement('strong');title.textContent=t[0];const p=document.createElement('p');p.textContent=t[1];const buttons=document.createElement('div');
for(const [value,label] of [['reject',t[3]],['allow',t[2]]]){const b=document.createElement('button');b.type='button';b.textContent=label;b.addEventListener('click',()=>{const previous=choice;choice=value;try{localStorage.setItem(key,value)}catch{}panel.hidden=true;if(value==='allow')activate();else if(previous==='allow')location.reload()});buttons.append(b)}
const policy=document.createElement('a');policy.className='nexdo-cookie-policy-link';policy.href=(lang==='fr'||lang==='ar'?'/'+lang:'')+'/cookie-policy.html';policy.textContent=({en:'Cookie policy',fr:'Politique de cookies',ar:'سياسة الكوكيز'})[lang]||'Cookie policy';panel.append(title,p,policy,buttons);document.body.append(panel);
for(const b of document.querySelectorAll('[data-nexdo-cookie-preferences]'))b.addEventListener('click',()=>{panel.hidden=false;buttons.firstElementChild.focus()});
if(choice!=='allow'&&choice!=='reject')panel.hidden=false;
})();