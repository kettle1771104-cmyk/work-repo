// Fixed local fixture: no user-supplied URLs or executable inputs.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const http = require('node:http');
const fs = require('node:fs/promises');

const html = `<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>work-repo browser fixture</title><style>
*{box-sizing:border-box}body{margin:0;background:#eef2f7;font:18px system-ui;color:#172b42}
main{max-width:760px;margin:64px auto;padding:40px;border:1px solid #cbd5e1;border-radius:16px;background:white}
h1{font-size:36px;margin:12px 0}p{line-height:1.5}button{font:inherit;padding:12px 22px;background:#173f70;color:white;border:0;border-radius:8px}
#status{padding:16px;background:#e8f5ec;border-radius:8px;font-weight:bold}
small{color:#51657a;letter-spacing:2px}
</style></head><body><main><small>WORK-REPO / BROWSER SMOKE</small>
<h1>Browser verification fixture</h1><p>This local page verifies that Chromium can render a page, click a button and capture a screenshot.</p>
<button id="check">Run check</button><p id="status" role="status">Ready</p>
<script>document.querySelector('#check').addEventListener('click',()=>{document.querySelector('#status').textContent='PASS: button clicked';});</script>
</main></body></html>`;

(async () => {
  const server = http.createServer((req, res) => {
    res.writeHead(200, {'Content-Type':'text/html; charset=utf-8'});
    res.end(html);
  });
  let browser;
  await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', resolve);
  });
  try {
    const url = 'http://127.0.0.1:' + server.address().port;
    await fs.mkdir('browser-output', {recursive:true});
    browser = await chromium.launch({headless:true});
    const page = await browser.newPage({viewport:{width:1000,height:600}, deviceScaleFactor:1});
    const response = await page.goto(url, {timeout:15000});
    assert.equal(response.status(), 200);
    assert.equal(await page.title(), 'work-repo browser fixture');
    assert.equal(await page.getByRole('status').textContent(), 'Ready');
    await page.screenshot({path:'browser-output/before.png'});
    await page.getByRole('button', {name:'Run check'}).click({timeout:5000});
    assert.equal(await page.getByRole('status').textContent(), 'PASS: button clicked');
    await page.screenshot({path:'browser-output/after.png'});
    const result = {http_status:response.status(), title:await page.title(), status:await page.getByRole('status').textContent(), chromium:browser.version(), viewport:page.viewportSize()};
    await fs.writeFile('browser-output/result.json', JSON.stringify(result,null,2)+'\n');
    console.log(JSON.stringify(result));
  } finally {
    try { if (browser) await browser.close(); }
    finally { await new Promise(resolve => server.close(resolve)); }
  }
})().catch(error => { console.error(error); process.exitCode=1; });
