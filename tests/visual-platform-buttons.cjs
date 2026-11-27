/* Chromium regression checks for both themes, all platform badges, hover, and mobile.
   This runs against the generated site via local HTTP and fails CI on contrast
   regressions, overlap, wrong button size, or missing hover animation. */
const { chromium, devices } = require('playwright');
const assert = require('node:assert/strict');

const fs=require('node:fs');
const pages=[
 '/apps/blender/','/apps/canva-desktop/','/apps/7-zip/',
 '/mobile/apps/whatsapp-310633997/','/games/apps/candywrapper-harmonyhoney/',
 '/fr/apps/canva-desktop/','/ar/mobile/apps/whatsapp-310633997/'
];
for(const kind of ['wordpress-plugins','ai-tools','mcp','browser-extensions','tv-apps']){
 const state=JSON.parse(fs.readFileSync('auto_agent/state/'+kind+'-published.json','utf8'));
 for(const locale of ['','/fr','/ar'])if(state.length)pages.push(locale+'/'+kind+'/apps/'+state[0].slug+'/');
}
const host='http://127.0.0.1:8899';
function rgb(s){
 const v=s.match(/rgba?\((\d+),\s*(\d+),\s*(\d+)/i);
 assert(v,'invalid rgb '+s);return v.slice(1).map(Number);
}
function luminance(c){
 const x=c.map(v=>{let n=v/255;return n<=.04045?n/12.92:Math.pow((n+.055)/1.055,2.4)});
 return .2126*x[0]+.7152*x[1]+.0722*x[2];
}
function contrast(a,b){
 const l1=luminance(rgb(a)),l2=luminance(rgb(b));return (Math.max(l1,l2)+.05)/(Math.min(l1,l2)+.05);
}
(async()=>{
 const browser=await chromium.launch({headless:true});
 let count=0;
 try{
  for(const mobile of [false,true]){
   const ctx=await browser.newContext({viewport:mobile?{width:390,height:844}:{width:1366,height:820},hasTouch:mobile,isMobile:mobile,
      reducedMotion:'no-preference'});
   for(const path of pages){
    const page=await ctx.newPage();
    await page.goto(host+path,{waitUntil:'domcontentloaded'});
    await page.waitForSelector('.nexdo-platform-grid .nexdo-platform-download');
    for(const theme of ['dark','light']){
     await page.evaluate(t=>{document.documentElement.dataset.theme=t;document.documentElement.style.colorScheme=t},theme);
     const buttons=await page.locator('.nexdo-platform-grid .nexdo-platform-download').evaluateAll(els=>els.map(el=>{
       let s=getComputedStyle(el),box=el.getBoundingClientRect();
       let text=el.querySelector('.nexdo-platform-label strong');
       let computed=text?getComputedStyle(text):null;
       return {name:el.getAttribute('data-platform'),bg:s.backgroundColor,fg:s.color,
        textFg:computed?.color??s.color,svgFg:el.querySelector('svg')?getComputedStyle(el.querySelector('svg')).color:null,
        x:box.x,y:box.y,w:box.width,h:box.height,scroll:el.scrollWidth,client:el.clientWidth};
     }));
     assert(buttons.length>=1,path+' no buttons');
     for(const b of buttons){
      assert(b.w>=70&&b.h>=42,path+' '+b.name+' zero/undersized');
      assert(contrast(b.bg,b.fg)>=7,path+' '+theme+' '+b.name+' contrast '+contrast(b.bg,b.fg));
      assert(contrast(b.bg,b.textFg)>=7,path+' '+theme+' '+b.name+' label contrast '+JSON.stringify({bg:b.bg,fg:b.fg,label:b.textFg,svg:b.svgFg}));
      if(b.svgFg)assert(contrast(b.bg,b.svgFg)>=3,path+' '+theme+' '+b.name+' icon contrast');
     }
     for(let i=0;i<buttons.length;i++)for(let k=i+1;k<buttons.length;k++){
      const a=buttons[i],b=buttons[k];
      const overlap=Math.max(0,Math.min(a.x+a.w,b.x+b.w)-Math.max(a.x,b.x))
        *Math.max(0,Math.min(a.y+a.h,b.y+b.h)-Math.max(a.y,b.y));
      assert(overlap<2,path+' overlapping download badges '+a.name+' '+b.name);
     }
     if(buttons.length===2){
       assert(Math.abs(buttons[0].w-buttons[1].w)<=2,path+' unequal widths');
       assert(Math.abs(buttons[0].h-buttons[1].h)<=2,path+' unequal heights');
     }
     if(!mobile){
      const first=page.locator('.nexdo-platform-grid .nexdo-platform-download').first();
      await first.hover();
      const anim=await first.evaluate(el=>getComputedStyle(el,'::before').animationName);
      assert(anim.includes('nexdoStoreHoverPulse'),path+' '+theme+' hover inactive');
      await page.mouse.move(0,0);
      const after=await first.evaluate(el=>getComputedStyle(el,'::before').animationName);
      assert(after==='none',path+' '+theme+' hover did not stop on pointer exit');
     }
     count++;
    }
    await page.close();
   }
   await ctx.close();
  }
  console.log('PASS:',count,'browser/page/theme cases, real computed contrast, hover animation, exit, equal buttons and overlap.');
 }finally{await browser.close()}
})().catch(e=>{console.error(e.stack||e);process.exit(1)});
