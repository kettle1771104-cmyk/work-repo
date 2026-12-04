const {test}=require('node:test');
const assert=require('node:assert/strict');
const {compareTrace}=require('../tools/runtime_asset_fixture.cjs');
const expected=[{id:'manifest',mime:'application/json',size:10,sha256:'a'.repeat(64)},{id:'weight',mime:'application/octet-stream',size:4,sha256:'b'.repeat(64)}];
const observed=()=>expected.map(x=>({...x,status:200}));
test('complete matching trace passes',()=>assert.equal(compareTrace(expected,observed()).status,'pass'));
test('absent required runtime resource is incomplete',()=>assert.equal(compareTrace(expected,observed().slice(0,1)).status,'incomplete'));
test('failed, HTML fallback, truncated or changed bytes fail',()=>{
  for(const patch of [{status:404},{mime:'text/html'},{size:3},{sha256:'c'.repeat(64)}]){
    const a=observed(); Object.assign(a[1],patch);assert.equal(compareTrace(expected,a).status,'fail');
  }
});
test('extra or duplicate resource IDs fail',()=>{
  for(const extra of [{...observed()[0]},{...observed()[0],id:'other'}])assert.equal(compareTrace(expected,[...observed(),extra]).status,'fail');
});
test('unavailable body evidence does not pass',()=>{
  const a=observed();a[1].sha256=null;a[1].size=null;assert.equal(compareTrace(expected,a).status,'incomplete');
});
