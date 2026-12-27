const {chromium}=require('playwright'), {pathToFileURL}=require('node:url'), fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict');
(async()=>{
 const out=path.resolve(process.argv[2]);
 fs.mkdirSync(out,{recursive:true});
 const app=await chromium.launch({channel:process.env.BROWSER_CHANNEL||'chrome',headless:true});
 try{
  const p=await app.newPage({locale:'zh-CN',viewport:{width:390,height:880},offline:true,acceptDownloads:true});
  const errors=[];p.on('pageerror',err=>errors.push(err));p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push(req.url())});
  const maker=pathToFileURL(path.resolve(__dirname,'../make.html')).href;
  const generate=async(name)=>{
   const d=p.waitForEvent('download',{timeout:3000});
   await p.locator('#go').click();
   const file=path.join(out,name+'.html');await(await d).saveAs(file);
   await p.goto(pathToFileURL(file).href);
   assert.deepEqual(errors,[]);
   assert(await p.locator('h1').innerText());
   assert.equal(await p.locator('img').count(),0)
  };
  await p.goto(maker);
  assert.deepEqual(errors,[]);
  await p.screenshot({path:path.join(out,'maker.png')});
  await p.locator('#demo').click();await generate('demo');
  assert.equal(await p.locator('#count').innerText(),'25');
  assert.equal(await p.locator('nav button').count(),5);
  assert.equal(await p.locator('#clock button').count(),24);
  assert.equal(await p.locator('#calendar button').count(),24);
  await p.goto(maker);
  await p.locator('#lang').click();
  await p.locator('#year').fill('2026');await p.locator('#notes').fill('2026-02-29 impossible');
  await p.locator('#go').click();assert((await p.locator('#status').innerText()).includes('Line 1'));
  await p.locator('#notes').fill('2026-03-01 </script><img src=x> $&\n2026-04-01 ONE THREAD');
  await generate('raw');
  assert.equal(await p.locator('#clock button').count(),7);
  assert((await p.locator('#body').innerText()).includes('</script><img src=x> $&'));
  await p.goto(maker);
  await p.locator('#year').fill('2026');await p.locator('#notes').fill('2026-01-01 third\n2026-03-04 noleak');
  await p.locator('summary').click();
  await p.locator('#story').fill(JSON.stringify({title:["Small","world"],deck:"Once",tracks:[{title:"One",body:"A thing",refs:[1]}]}));
  await generate('manual');
  assert(!fs.readFileSync(path.join(out,'manual.html'),'utf8').includes('noleak'));
  assert.deepEqual(errors,[]);
  console.log('Portable OK: offline demo, invalid dates, literal unsafe text, two languages, references and downloads')
 }finally{await app.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
