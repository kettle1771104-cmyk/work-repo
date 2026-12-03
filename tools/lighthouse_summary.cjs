'use strict';
const fs=require('node:fs');
const KEYS=['first-contentful-paint','largest-contentful-paint','total-blocking-time','cumulative-layout-shift','speed-index'];
const CATS=['accessibility','best-practices','performance','seo'];
const validScore=s=>Number.isFinite(s)&&s>=0&&s<=1;
const validId=s=>typeof s==='string'&&/^[a-z0-9][a-z0-9-]{0,99}$/.test(s);
function summarize(r){
  if(!r||typeof r!=='object'||!r.categories||!r.audits||!/^\d+\.\d+\.\d+(?:-[a-z0-9.-]+)?$/i.test(r.lighthouseVersion||'')) throw Error('Invalid Lighthouse report');
  if(r.runtimeError) throw Error('Lighthouse runtime error');
  const categories={}, refs=new Map();
  for(const key of CATS){
    if(!Object.hasOwn(r.categories,key)) continue;
    const c=r.categories[key];
    if(!c||!(c.score===null||validScore(c.score))||!Array.isArray(c.auditRefs)) throw Error('Invalid category');
    categories[key]=c.score===null?null:Math.round(c.score*100);
    for(const a of c.auditRefs){if(!validId(a?.id)) throw Error('Invalid audit ID'); if(!refs.has(a.id))refs.set(a.id,new Set()); refs.get(a.id).add(key);}
  }
  if(!Object.keys(categories).length) throw Error('Invalid categories');
  const issues=[],auditErrors=[],missingAudits=[],unscored={manual:0,notApplicable:0,informative:0,other:0};
  for(const id of [...refs.keys()].sort()){
    const a=Object.hasOwn(r.audits,id)?r.audits[id]:null;
    if(!a){missingAudits.push(id);continue;}
    if(a.scoreDisplayMode==='error'){auditErrors.push(id);continue;}
    if(['manual','notApplicable','informative'].includes(a.scoreDisplayMode)){unscored[a.scoreDisplayMode]++;continue;}
    if(!['binary','numeric','metricSavings','opportunity'].includes(a.scoreDisplayMode)||!validScore(a.score)){unscored.other++;continue;}
    if(a.score<1)issues.push({id,score:a.score,categories:[...refs.get(id)].sort()});
  }
  const metrics={};
  for(const id of KEYS){const a=r.audits[id];metrics[id]=Number.isFinite(a?.numericValue)&&['millisecond','unitless','byte','second','percent'].includes(a.numericUnit)?{value:a.numericValue,unit:a.numericUnit}:null;}
  return {schemaVersion:1,lighthouseVersion:r.lighthouseVersion,formFactor:['mobile','desktop'].includes(r.configSettings?.formFactor)?r.configSettings.formFactor:null,categories,issues,auditErrors,missingAudits,unscored,metrics,warningCount:Array.isArray(r.runWarnings)?r.runWarnings.length:0};
}
if(require.main===module){try{if(process.argv.length!==3)throw Error('Usage: node lighthouse_summary.cjs report.json');const path=process.argv[2];if(fs.statSync(path).size>50*1024*1024)throw Error('Report too large');console.log(JSON.stringify(summarize(JSON.parse(fs.readFileSync(path,'utf8'))),null,2));}catch(e){console.error('Lighthouse summary failed');process.exitCode=1;}}
module.exports={summarize};
