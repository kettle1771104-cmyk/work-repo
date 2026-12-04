// Fixed synthetic, offline state fixture. No user-supplied HTML, URL or commands.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');

function markup(stale) {
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>State fixture</title><style>
  *{box-sizing:border-box}body{margin:0;background:#edf2f7;color:#172b42;font:16px system-ui}main{max-width:760px;margin:auto;padding:20px}h1{font-size:26px;margin:0 0 14px}section{background:white;border:1px solid #cbd5e1;border-radius:8px;padding:14px;margin:12px 0}h2{font-size:19px;margin:0 0 8px}label{display:block;font-weight:bold}input,button{font:inherit;padding:10px;border:1px solid #8594a3;border-radius:5px}input{max-width:100%;width:280px}button{background:#fff;color:#173f70}li{margin:8px 0}ul{padding-left:22px}button:focus-visible,input:focus-visible{outline:3px solid #2367b1}small{color:#526476}
  </style></head><body><main data-state="loading"><h1>Find an item</h1><small>Fixed synthetic fixture</small><section><label for="q">Search items</label><input type="search" id="q"><button id="clear">Clear</button></section><section aria-label="Results"><h2>Results</h2><ul id="results"></ul></section><section aria-label="Recommendations"><h2>Recommendations</h2><ul id="recommendations"></ul></section><section aria-label="Detail" id="detail" hidden><h2 id="detail-title"></h2><button id="back">Back to results</button></section></main><script>
  const stale=${stale ? 'true' : 'false'};
  const rows=[['alpha','Alpha'],['beta','Beta'],['gamma','Gamma']];
  const q=document.querySelector('#q'), main=document.querySelector('main');
  let selected=null, timer;
  function render(){
    const query=q.value.toLowerCase();
    const filtered=rows.filter(([id])=>id.includes(query));
    const visible=selected?filtered.filter(([id])=>id===selected):filtered;
    document.querySelector('#results').replaceChildren(...visible.map(([id,label])=>{
      const li=document.createElement('li');li.dataset.id=id;
      const button=document.createElement('button');button.textContent='View '+label;
      button.onclick=()=>{selected=id;schedule()};li.append(button);return li;
    }));
    const rec=document.querySelector('#recommendations');
    if(!stale || !rec.children.length) rec.replaceChildren(...visible.map(([id,label])=>{
      const li=document.createElement('li');li.dataset.id=id;li.textContent=label;return li;
    }));
    document.querySelector('#detail').hidden=!selected;
    document.querySelector('#detail-title').textContent=selected?rows.find(([id])=>id===selected)[1]:'';
    main.dataset.state=(query||'all')+':'+(selected||'list');
  }
  function schedule(){main.dataset.state='pending';clearTimeout(timer);timer=setTimeout(render,30)}
  q.oninput=()=>{selected=null;schedule()};
  document.querySelector('#clear').onclick=()=>{q.value='';selected=null;schedule()};
  document.querySelector('#back').onclick=()=>{selected=null;schedule()};
  render();</script></body></html>`;
}

async function ids(page, panel) {
  return page.getByRole('region',{name:panel,exact:true}).locator('[data-id]:visible').evaluateAll(nodes=>nodes.map(n=>n.dataset.id));
}

async function state(page, key, expected) {
  await page.locator('main[data-state="'+key+'"]').waitFor({state:'attached',timeout:5000});
  assert.deepEqual(await ids(page,'Results'),expected,'results IDs');
  assert.deepEqual(await ids(page,'Recommendations'),expected,'recommendations IDs');
}

async function metrics(page) {
  return page.evaluate(()=>({width:document.documentElement.clientWidth,
    scrollWidth:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight,
    searchTop:Math.round(document.querySelector('#q').getBoundingClientRect().top),
    renderedTextChars:document.querySelector('main').innerText.length}));
}

async function exercise(browser, vp, stale, output) {
  const context=await browser.newContext({viewport:{width:vp.width,height:vp.height},serviceWorkers:'block'});
  try {
    await context.route('**/*',route=>route.abort('blockedbyclient'));
    const page=await context.newPage();let errors=0;page.on('pageerror',()=>errors++);
    await page.setContent(markup(stale));
    await state(page,'all:list',['alpha','beta','gamma']);
    const initial=await metrics(page);
    assert.equal(initial.width,initial.scrollWidth,'horizontal overflow');
    if(!stale) await page.screenshot({path:path.join(output,vp.id+'-initial.png')});
    await page.getByRole('searchbox',{name:'Search items'}).fill('alpha');
    await page.locator('main[data-state="alpha:list"]').waitFor({state:'attached',timeout:5000});
    if(stale) {
      await page.screenshot({path:path.join(output,vp.id+'-stale.png')});
      await assert.rejects(()=>state(page,'alpha:list',['alpha']), e=>e.code==='ERR_ASSERTION' && e.message.startsWith('recommendations IDs'));
      assert.equal(errors,0);
      return {detected:true};
    }
    await state(page,'alpha:list',['alpha']);
    const filtered=await metrics(page);
    assert.equal(filtered.width,filtered.scrollWidth,'horizontal overflow');
    await page.screenshot({path:path.join(output,vp.id+'-filtered.png')});
    await page.getByRole('button',{name:'View Alpha',exact:true}).click();
    await state(page,'alpha:alpha',['alpha']);
    assert.equal(await page.getByRole('region',{name:'Detail',exact:true}).getByRole('heading').innerText(),'Alpha');
    await page.getByRole('button',{name:'Back to results',exact:true}).click();
    await state(page,'alpha:list',['alpha']);
    await page.getByRole('searchbox',{name:'Search items'}).fill('beta');
    await state(page,'beta:list',['beta']);
    await page.getByRole('button',{name:'Clear',exact:true}).click();
    await state(page,'all:list',['alpha','beta','gamma']);
    assert.equal(errors,0);
    return {initial,filtered,actions:5};
  } finally {await context.close();}
}

async function runFixture(browser, output) {
  await fs.mkdir(output,{recursive:true});
  const results=[];
  for(const vp of [{id:'desktop',width:1440,height:900},{id:'mobile',width:390,height:844}]) {
    const negative=await exercise(browser,vp,true,output);
    const fixed=await exercise(browser,vp,false,output);
    results.push({viewport:vp.id,fixed:'pass',staleDetected:negative.detected,...fixed,visualReview:'not_checked',humanEvaluation:'not_checked'});
  }
  return results;
}

async function main() {
  const {chromium}=require('playwright');
  const browser=await chromium.launch({headless:true});
  try {
    const output='browser-output/state';
    const result={chromium:browser.version(),results:await runFixture(browser,output)};
    await fs.writeFile(path.join(output,'result.json'),JSON.stringify(result,null,2)+'\n');
    console.log(JSON.stringify(result));
  } finally {await browser.close();}
}
if(require.main===module) main().catch(e=>{console.error(e);process.exitCode=1;});
module.exports={runFixture};
