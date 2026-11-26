const {chromium}=require('playwright');const assert=require('node:assert/strict');
(async()=>{const browser=await chromium.launch();try{
for(const width of [390,1366]){const ctx=await browser.newContext({viewport:{width,height:900},reducedMotion:'reduce'});const page=await ctx.newPage();await page.route('**/*',r=>new URL(r.request().url()).hostname==='127.0.0.1'?r.continue():r.abort());
for(const path of ['/security-tools.html','/mobile/','/games/','/latest/']){
 await page.goto('http://127.0.0.1:8765'+path);const side=page.locator('.nexdo-category-sidebar');await side.waitFor();
 const card=page.locator('.nexdo-directory-tile').first();await card.waitFor();assert.equal(await card.locator('.nexdo-app-rating').count(),1);
 const pos=await page.locator('.nexdo-category-shell').evaluate(e=>{const [a,b]=e.children;const x=a.getBoundingClientRect(),y=b.getBoundingClientRect();return {right:y.left>=x.right-2,below:y.top>=x.bottom-2,columns:getComputedStyle(a).gridTemplateColumns.split(' ').length}});
 assert(width>960?pos.right&&pos.columns===8:pos.below&&pos.columns===3,JSON.stringify(pos));
 }
 await page.goto('http://127.0.0.1:8765/');await page.locator('.nexdo-featured-direct .nexdo-app-rating').first().waitFor();assert.equal(await page.locator('.nexdo-category-sidebar').count(),0);
 const link=await page.locator('.nexdo-featured-direct').first().getAttribute('href');await page.goto('http://127.0.0.1:8765'+link);await page.locator('h1 + .nexdo-app-rating').waitFor();
 await ctx.close();
}console.log('Category sidebar layout, review labels, featured links, detail ratings verified');
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
