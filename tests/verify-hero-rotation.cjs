const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch();try{
for(const [locale,route] of [['en','/'],['fr','/fr/'],['ar','/ar/']]){
 const page=await browser.newPage({viewport:{width:360,height:800}});
 await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
 await page.goto('http://127.0.0.1:8765'+route);
 const box=page.locator('[data-nexdo-hero-rotation]');
 await box.waitFor();
 const slides=JSON.parse(await box.getAttribute('data-nexdo-hero-rotation'));
 assert.equal(slides.length,4);
 const button=box.locator('.nexdo-hero-rotation-control');
 await button.waitFor();
 for(let i=0;i<5;i++){
  const expected=slides[i%4];
  if(i>0)await page.waitForFunction(t=>{const h=document.querySelector('[data-hero-title]');return h.hasAttribute('data-hero-typing')&&h.getAttribute('aria-label')===t&&h.textContent!==t;},expected[0],{timeout:6500});
  await page.waitForFunction(t=>document.querySelector('[data-hero-title]').textContent===t,expected[0],{timeout:6500});
  assert.equal(await box.locator('[data-hero-description]').textContent(),expected[1]);
  const geometry=await box.locator('[data-hero-title]').evaluate(h=>{
   const lines=[...h.querySelectorAll('.nexdo-hero-line')];return {count:lines.length,lines:lines.map(line=>{const range=document.createRange();range.selectNodeContents(line);return {width:range.getBoundingClientRect().width,height:line.getBoundingClientRect().height,top:line.getBoundingClientRect().top};}),width:h.clientWidth};
  });
  const colors=await box.locator('[data-hero-title]').evaluate(h=>{
   const root=document.documentElement,previous=root.dataset.theme,out={};
   for(const theme of ['dark','light']){root.dataset.theme=theme;out[theme]=[...h.children].map(n=>getComputedStyle(n).color);}
   if(previous)root.dataset.theme=previous;else delete root.dataset.theme;
   return out;
  });
  assert.deepEqual(colors.dark,['rgb(255, 255, 255)','rgb(234, 185, 79)']);
  assert.deepEqual(colors.light,['rgb(17, 17, 17)','rgb(23, 89, 199)']);
  assert.equal(geometry.count,2);
  assert(geometry.lines[1].top>geometry.lines[0].top,'Headline must be two lines');
  assert(geometry.lines.every(line=>line.width<=geometry.width+1),'Headline text overflows: '+JSON.stringify(geometry));
 }
 await button.click();
 const stopped=await box.locator('[data-hero-title]').textContent();
 await page.waitForTimeout(3200);
 assert.equal(await box.locator('[data-hero-title]').textContent(),stopped);
 await page.close();
}
console.log('Hero rotation: four synchronized localized slides, three-second loop and pause verified');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
