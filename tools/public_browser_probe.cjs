// Read-only public fixture validation. Fixed targets, not a general URL service.
const {selectProfile} = require('./browser_policy.cjs');
const fs = require('node:fs/promises');
const assert = require('node:assert/strict');

const viewports = [
  {id:'desktop', width:1440, height:900},
  {id:'mobile', width:390, height:844},
];

function allowed(url, method, origin) {
  try {
    const u = new URL(url);
    return u.protocol === 'https:' && u.origin === origin &&
      !u.username && !u.password && ['GET','HEAD'].includes(method);
  } catch { return false; }
}

async function inspect(browser, target, vp) {
  const origin = new URL(target.url).origin;
  const context = await browser.newContext({
    viewport:{width:vp.width,height:vp.height},
    deviceScaleFactor:1, isMobile:vp.id === 'mobile', hasTouch:vp.id === 'mobile',
    acceptDownloads:false, serviceWorkers:'block',
  });
  let blocked=0, requestFailures=0, pageErrors=0;
  try {
    // Explicitly reject redirects before the browser can follow them.
    await context.route('**/*', async route => {
      const req=route.request();
      if (!allowed(req.url(),req.method(),origin)) {
        blocked++; await route.abort('blockedbyclient'); return;
      }
      try {
        const res=await route.fetch({maxRedirects:0,timeout:12000});
        if (res.status()>=300 && res.status()<400) {
          blocked++; await route.abort('blockedbyclient'); return;
        }
        await route.fulfill({response:res});
      } catch {
        requestFailures++; await route.abort('failed').catch(()=>{});
      }
    });
    await context.routeWebSocket('**/*', ws => ws.close());
    const page=await context.newPage();
    page.on('pageerror',()=>pageErrors++);
    const res=await page.goto(target.url,{waitUntil:'load',timeout:25000});
    assert.ok(res && res.ok(),'Public fixture did not return HTTP 2xx');
    assert.equal(new URL(page.url()).origin,origin);
    const metrics=await page.evaluate(()=>({
      title:document.title.slice(0,160),
      language:document.documentElement.lang || null,
      descriptionPresent:!!document.querySelector('meta[name="description"]')?.content?.trim(),
      canonicalPresent:!!document.querySelector('link[rel="canonical"]')?.href,
      robots:document.querySelector('meta[name="robots"]')?.content?.slice(0,160)||null,
      viewportMeta:!!document.querySelector('meta[name="viewport"]')?.content,
      h1Count:document.querySelectorAll('h1').length,
      layoutWidth:document.documentElement.clientWidth,
      scrollWidth:document.documentElement.scrollWidth,
      horizontalOverflow:document.documentElement.scrollWidth>document.documentElement.clientWidth+1,
    }));
    await page.screenshot({path:'public-output/'+target.id+'-'+vp.id+'.png',timeout:12000,animations:'disabled'});
    return {target:target.id,viewport:vp.id,httpStatus:res.status(),blocked,requestFailures,pageErrors,...metrics};
  } finally { await context.close(); }
}

async function main() {
  if(process.argv.length !== 3) throw new Error('Exactly one profile is required');
  const target=selectProfile(process.argv[2]);
  const {chromium}=require('playwright');
  // Policy assertions before starting Chromium.
  const o='https://example.com';
  assert.equal(allowed(o+'/', 'GET',o),true);
  for (const [url,method] of [['http://example.com/','GET'],['https://example.com:444/','GET'],['https://example.com.evil.test/','GET'],['https://example.com@127.0.0.1/','GET'],['https://user@example.com/','GET'],['https://example.com/','POST'],['file:///etc/passwd','GET']]) {
    assert.equal(allowed(url,method,o),false);
  }
  await fs.mkdir('public-output',{recursive:true});
  const browser=await chromium.launch({headless:true});
  const results=[];
  try {
    for (const vp of viewports) {
      try {
        const result=await inspect(browser,target,vp);
        results.push(result);
        console.log(JSON.stringify(result));
      } catch(e) {
        const result={target:target.id,viewport:vp.id,error:e.name||'Error'};
        results.push(result); console.log(JSON.stringify(result));
        process.exitCode=1;
      }
    }
  } finally {
    await browser.close();
    await fs.writeFile('public-output/result.json',JSON.stringify(results,null,2)+'\n');
  }
}
main().catch(e=>{console.error(e.name + ': browser probe failed');process.exitCode=1;});
