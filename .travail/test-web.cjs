const {chromium}=require('C:/Users/amine/.claude/khalead/outils/powerbi/node_modules/playwright');
const assert=require('node:assert');
(async()=>{
 const b=await chromium.launch({channel:"chrome",headless:true});
 try{
 const p=await b.newPage({viewport:{width:1366,height:920}});
 p.on('pageerror',err=>console.error(err));
 await p.goto(require('url').pathToFileURL(require('path').resolve('Tableau_de_bord.html')).href);
 await p.screenshot({path:'tmp/web.png',fullPage:true});
 const amount=async()=> (await p.locator('#stats b').first().innerText()).replace(/\s/g,'');
 assert.equal(await amount(),'1655505,60');
 await p.selectOption('#channel','web'); assert.equal(await amount(),'615702,40');
 await p.selectOption('#month','01');assert.equal(await amount(),'61322,30');
 console.log(await p.locator('#note').innerText());
 await p.click('#reset');assert.equal(await amount(),'1655505,60');assert.equal(await p.locator('.rank').count(),10);
 await p.setViewportSize({width:390,height:844});
 await p.waitForTimeout(300);
 console.log(await p.evaluate(()=>[document.documentElement.scrollWidth,window.innerWidth]));
 }finally{await b.close()}
})()
