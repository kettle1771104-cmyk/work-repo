'use strict';
// Feasibility test of Lighthouse itself; no external URL or issue content accepted.
const http=require('node:http');
const fs=require('node:fs/promises');
const {execFile}=require('node:child_process');
const {promisify}=require('node:util');
const assert=require('node:assert/strict');
const run=promisify(execFile);
const html='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="A fixed Lighthouse diagnostic test fixture."><title>work-repo Lighthouse fixture</title></head><body><main><h1>Lighthouse fixture</h1><p>Local-only diagnostic validation.</p><button id="unlabelled"></button><img src="/fixture.svg" width="80" height="80"></main></body></html>';
const svg='<svg xmlns="http://www.w3.org/2000/svg" width="80" height="80"><rect width="80" height="80" fill="blue"/></svg>';
async function main(){
  assert.equal(process.argv.length,2,'No input arguments allowed');
  const server=http.createServer((req,res)=>{
    if(req.url==='/fixture.svg'){res.writeHead(200,{'Content-Type':'image/svg+xml'});res.end(svg);}
    else if(req.url==='/'){res.writeHead(200,{'Content-Type':'text/html; charset=utf-8'});res.end(html);}
    else if(req.url==='/robots.txt'){res.writeHead(200,{'Content-Type':'text/plain'});res.end('User-agent: *\nAllow: /\n');}
    else{res.writeHead(404);res.end('Not found');}
  });
  await new Promise((resolve,reject)=>{server.once('error',reject);server.listen(0,'127.0.0.1',resolve);});
  try{
    const url='http://127.0.0.1:'+server.address().port+'/';
    await fs.mkdir('lighthouse-output',{recursive:true});
    await run('./node_modules/.bin/lighthouse',[url,'--quiet','--chrome-flags=--headless','--no-enable-error-reporting','--only-categories=performance,accessibility,best-practices,seo','--output=json','--output=html','--output-path=./lighthouse-output/fixture','--max-wait-for-load=30000'],{timeout:120000,maxBuffer:4*1024*1024});
    const report=JSON.parse(await fs.readFile('lighthouse-output/fixture.report.json','utf8'));
    assert.ok(!report.runtimeError,'Lighthouse runtime error');
    const categories={};
    for(const key of ['performance','accessibility','best-practices','seo']){
      const score=report.categories[key]?.score;
      assert.ok(Number.isFinite(score)&&score>=0&&score<=1,'Invalid category score: '+key);
      categories[key]=Math.round(score*100);
    }
    const auditScores={};
    for(const key of ['document-title','image-alt','button-name']){
      auditScores[key]=report.audits[key]?.score;
    }
    assert.equal(auditScores['document-title'],1,'Expected known good title');
    assert.equal(auditScores['image-alt'],0,'Expected missing image alt to be detected');
    assert.equal(auditScores['button-name'],0,'Expected unlabelled button to be detected');
    const metrics={};
    for(const key of ['first-contentful-paint','largest-contentful-paint','total-blocking-time','cumulative-layout-shift']){
      metrics[key]=report.audits[key]?.numericValue??null;
    }
    const summary={fixture:'local-only',lighthouseVersion:report.lighthouseVersion,formFactor:report.configSettings.formFactor,categories,auditScores,metrics,warningCount:report.runWarnings?.length??0};
    await fs.writeFile('lighthouse-output/summary.json',JSON.stringify(summary,null,2)+'\n');
    console.log(JSON.stringify(summary));
  }finally{server.closeAllConnections();await new Promise(resolve=>server.close(resolve));}
}
main().catch(e=>{console.error(e.message);if(e.stderr)console.error(String(e.stderr).slice(-3000));process.exitCode=1;});
