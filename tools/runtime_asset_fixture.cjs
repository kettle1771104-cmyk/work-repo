// Fixed loopback-only fixture for work-repo's own development. No input URLs.
const assert=require('node:assert/strict');
const http=require('node:http');
const crypto=require('node:crypto');
const fs=require('node:fs/promises');
const {deadline}=require('./fixture_deadline.cjs');
const sha256=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');

function compareTrace(expected,observed){
  const byId=new Map(expected.map(x=>[x.id,x]));
  const seen=new Set(), fail=new Set(), missing=new Set();
  for(const x of observed){
    if(!byId.has(x.id)||seen.has(x.id)){fail.add('unexpected_or_duplicate');continue;}
    seen.add(x.id);const e=byId.get(x.id);
    if(x.status!==null&&x.status!==200)fail.add('http_non200');
    else if(x.status===null)missing.add('response_unconfirmed');
    for(const key of ['mime','size','sha256']){
      if(x[key]===null||x[key]===undefined)missing.add('metadata_unconfirmed');
      else if(x[key]!==e[key])fail.add(key+'_mismatch');
    }
  }
  if(seen.size!==byId.size)missing.add('missing_required_resource');
  return {status:fail.size?'fail':missing.size?'incomplete':'pass',reasons:[...fail,...missing].sort()};
}

const page=Buffer.from('<!doctype html><html lang="en"><head><meta charset="utf-8"><link rel="icon" href="data:,"><title>Runtime fixture</title></head><body><button id="run">Run fixture</button><p role="status">Ready</p><script src="/app.js"></script></body></html>');
const app=Buffer.from(`document.querySelector('#run').onclick=async()=>{
  const status=document.querySelector('[role=status]');status.textContent='Running';
  try{
    const m=await fetch('/manifest.json');
    if(!m.ok||m.headers.get('content-type')!=='application/json')throw Error('manifest');
    const j=await m.json(), w=await fetch(j.weightsManifest[0].paths[0]);
    if(!w.ok||w.headers.get('content-type')!=='application/octet-stream')throw Error('weight');
    const bytes=new Uint8Array(await w.arrayBuffer());
    if(bytes.length!==4||bytes.join(',')!=='1,2,3,4')throw Error('bytes');
    status.textContent='Feature ready';
  }catch{status.textContent='Feature failed';}
};`);
const assets=new Map([
  ['/app.js',{id:'script',mime:'application/javascript',bytes:app}],
  ['/manifest.json',{id:'manifest',mime:'application/json',bytes:Buffer.from('{"weightsManifest":[{"paths":["/weights.bin"]}]}')}],
  ['/weights.bin',{id:'weight',mime:'application/octet-stream',bytes:Buffer.from([1,2,3,4])}],
]);
const expected=[...assets.values()].map(x=>({id:x.id,mime:x.mime,size:x.bytes.length,sha256:sha256(x.bytes)}));

async function exercise(browser,variant){
  const stage=name=>console.log('Runtime fixture '+variant+': '+name);
  stage('start');
  const server=http.createServer((req,res)=>{
    const item=assets.get(req.url);
    let status=200,mime='text/html',bytes=page;
    if(req.method!=='GET'||(req.url!=='/'&&!item)){status=404;bytes=Buffer.from('missing');}
    else if(item){({mime,bytes}=item);}
    if(req.url==='/weights.bin'&&variant==='missing'){status=404;mime='text/plain';bytes=Buffer.from('missing');}
    if(req.url==='/weights.bin'&&variant==='html'){mime='text/html';bytes=Buffer.from('<p>fallback</p>');}
    res.writeHead(status,{'Content-Type':mime,'Content-Length':bytes.length,'Cache-Control':'no-store'});res.end(bytes);
  });
  let context;
  try{
    await deadline('listen',new Promise((resolve,reject)=>{server.once('error',reject);server.listen(0,'127.0.0.1',resolve);}),5000);
    stage('listening');
    const origin='http://127.0.0.1:'+server.address().port;
    context=await deadline('new context',browser.newContext({serviceWorkers:'block'}),5000);
    context.setDefaultTimeout(5000);
    let blocked=0,errors=0,failed=0;
    await context.route('**/*',async route=>{
      const req=route.request(),u=new URL(req.url());
      if(req.method()!=='GET'||u.origin!==origin||u.search||u.hash||!(u.pathname==='/'||assets.has(u.pathname))){blocked++;await route.abort('blockedbyclient');return;}
      await route.continue();
    });
    const p=await deadline('new page',context.newPage(),5000),pending=[];
    p.on('pageerror',()=>errors++);p.on('requestfailed',()=>failed++);
    p.on('response',res=>{
      const u=new URL(res.url()),item=assets.get(u.pathname);
      if(u.origin!==origin||!item)return;
      pending.push((async()=>{
        const mime=(res.headers()['content-type']||'').split(';',1)[0].toLowerCase()||null;
        let size=null,digest=null;
        try{const raw=await deadline('response body '+item.id,res.body(),5000);if(raw.length<=4096){size=raw.length;digest=sha256(raw);}}catch(e){console.error('Runtime fixture '+variant+': body unavailable '+item.id+' ('+e.name+')');}
        return {id:item.id,status:res.status(),mime,size,sha256:digest};
      })());
    });
    stage('navigate');
    const res=await p.goto(origin+'/',{timeout:10000});assert.equal(res.status(),200);
    stage('click');
    await p.getByRole('button',{name:'Run fixture',exact:true}).click();
    stage('wait for feature');
    const wanted=variant==='good'?'Feature ready':'Feature failed';
    await p.getByText(wanted,{exact:true}).waitFor({timeout:5000});
    assert.equal(await p.getByRole('status').innerText(),wanted);
    stage('collect trace');
    const trace=await deadline('collect trace',Promise.all(pending),6000), verdict=compareTrace(expected,trace);
    stage('compare '+verdict.status);
    assert.equal(blocked,0);assert.equal(errors,0);assert.equal(failed,0);
    assert.equal(verdict.status,variant==='good'?'pass':'fail');
    if(variant==='missing')assert.ok(verdict.reasons.includes('http_non200'));
    if(variant==='html')assert.ok(verdict.reasons.includes('mime_mismatch'));
    return {variant,feature:wanted,trace,verdict};
  }finally{
    stage('close context');
    try{if(context)await deadline('close context',context.close(),5000);}
    finally{
      stage('close server');
      await deadline('close server',new Promise((resolve,reject)=>{
        server.close(error=>error?reject(error):resolve());
        server.closeAllConnections();
      }),5000);
      stage('closed');
    }
  }
}

async function main(){
  const {chromium}=require('playwright'),browser=await chromium.launch({headless:true,timeout:15000});
  try{
    const results=[];
    for(const variant of ['good','missing','html'])results.push(await exercise(browser,variant));
    const receipt={chromium:browser.version(),results};
    await fs.mkdir('browser-output',{recursive:true});
    await fs.writeFile('browser-output/runtime-assets.json',JSON.stringify(receipt,null,2)+'\n');
    console.log(JSON.stringify(receipt));
  }finally{await deadline('close browser',browser.close(),5000);}
}
if(require.main===module){
  // Last-resort bound for a stuck browser or connection cleanup; this is a failure.
  const watchdog=setTimeout(()=>{console.error('Runtime fixture overall deadline exceeded');process.exit(1);},90000);
  main().catch(e=>{console.error(e);process.exitCode=1;}).finally(()=>clearTimeout(watchdog));
}
module.exports={compareTrace};
