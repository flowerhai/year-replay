// Optional: NODE_PATH=<dir containing playwright> node tests/browser.cjs examples/replay.html <artifacts dir>
const {chromium}=require('playwright'), {pathToFileURL}=require('node:url'), fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict');
(async()=>{
 const input=path.resolve(process.argv[2]), out=path.resolve(process.argv[3]);
 fs.mkdirSync(out,{recursive:true});
 const app=await chromium.launch({channel:process.env.BROWSER_CHANNEL||'chrome',headless:true});
 try{
  for(const width of [1440,390,320,768]){
   const p=await app.newPage({viewport:{width,height:width>760?920:860},reducedMotion:'reduce',acceptDownloads:true,offline:true});
   const errors=[];p.on('pageerror',err=>errors.push(err));p.on('request',req=>{if(!req.url().startsWith('file:'))errors.push(req.url())});
   await p.goto(pathToFileURL(input).href);
   assert.deepEqual(errors,[]);
   for (const stage of ['cover','stories','rhythm']){
    await p.locator('#'+stage).evaluate((el)=>{if(el.id!=='cover')el.scrollIntoView()});
    const overflow=await p.evaluate(()=>document.body.scrollWidth>innerWidth||document.documentElement.scrollWidth>innerWidth);
    assert(!overflow,stage+' overflows '+width);
    if([390,1440].includes(width))await p.screenshot({path:path.join(out,stage+width+'.png')})
   }
   await p.locator('#flip').click();
   await p.locator('#flip[aria-label*="B"]').waitFor({timeout:2500});
   const tracks=await p.locator('nav button').count();
   for(let i=0;i<tracks;i++){
    assert.equal(await p.locator('[aria-current=true] span').innerText(),String(i+1).padStart(2,'0'));
    if(await p.locator('#notes').isVisible()){
     await p.locator('#notes summary').click();
     assert(await p.locator('#quotes blockquote').count()>0)
    }
    await p.locator('#next').click()
   }
   await p.locator('#share2').click();
   assert(!(await p.locator('#reveal').isChecked()));
   const secret=await p.locator('#h1').textContent();
   assert(!(await p.locator('#caption').inputValue()).includes(secret));
   const saved=async(name)=>{
    const download=p.waitForEvent('download',{timeout:5000});await p.locator('#save').click();
    const dest=path.join(out,name+'.png');await (await download).saveAs(dest);
    const file=fs.readFileSync(dest);assert.equal(file.readUInt32BE(16),1600);assert.equal(file.readUInt32BE(20),1000)
   };
   if(width===1440)await saved('public');
   await p.locator('#reveal').check();
   assert((await p.locator('#caption').inputValue()).includes(secret));
   if(width===1440)await saved('headline');
   if(width===390)await p.screenshot({path:path.join(out,'share.png')});
   await p.locator('#close').click();await p.locator('#share').click();
   assert(!(await p.locator('#reveal').isChecked()));
   assert.deepEqual(errors,[]);
   console.log('OK',width,'px',tracks,'tracks');
   await p.close()
  }
 }finally{await app.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
