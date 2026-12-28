const {chromium}=require('C:/Users/amine/.claude/khalead/outils/powerbi/node_modules/playwright');
const fs=require('fs'),url=require('url'),path=require('path');
(async()=>{
const b=await chromium.launch({channel:'chrome',headless:true});
try {
const p=await b.newPage({viewport:{width:1120,height:700},deviceScaleFactor:0.78});
for(let f of fs.readdirSync('docs/architecture')){
  await p.goto(url.pathToFileURL(path.resolve('docs/architecture',f)).href);
  const invalid=await p.evaluate(()=>[...document.querySelectorAll('text')].filter(t=>t.getBBox().x<0||t.getBBox().x+t.getBBox().width>1120).map(t=>t.textContent));
  console.log(f,invalid);
  await p.locator('svg').screenshot({path:'.travail/'+f+'.png'});
}
}finally{await b.close()}
})()
