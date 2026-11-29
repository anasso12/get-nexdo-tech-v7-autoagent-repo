const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
(async()=>{const browser=await chromium.launch();try{
for(const [lang,path] of [['en','/'],['fr','/fr/'],['ar','/ar/']]){
 const rows=JSON.parse(fs.readFileSync('site/assets/catalog-search-'+lang+'.json','utf8'));
 assert(rows.some(r=>r[2]==='page'&&r[1].endsWith('/blog/')));
 assert(rows.some(r=>r[2]==='category'&&r[1].endsWith('/games/')));
 const ghost=rows.find(r=>r[0].toLowerCase().includes('ghostery'));assert(ghost&&ghost[3]);
 const page=await browser.newPage({viewport:{width:1366,height:900}});
 await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
 await page.goto('http://127.0.0.1:8765'+path);
 const input=page.locator('.nexdo-catalog-search--desktop input');
 const opts=page.locator('.nexdo-catalog-search--desktop .nexdo-catalog-search-option');
 for(const [query,href] of [[ghost[0],ghost[1]],[rows.find(r=>r[2]==='category'&&r[1].endsWith('/games/'))[0],(lang==='en'?'':'/'+lang)+'/games/'],['blog',(lang==='en'?'':'/'+lang)+'/blog/']]){
  await input.fill(query);
  await page.waitForFunction(url=>[...document.querySelectorAll('.nexdo-catalog-search--desktop .nexdo-catalog-search-option')].some(a=>a.getAttribute('href')===url),href);
 }
 await input.fill('vpn');
 await opts.first().waitFor();
 assert(await opts.count()>0);
 await page.close();
}
console.log('Global search: localized pages, categories, apps and keywords verified');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
