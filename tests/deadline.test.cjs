const {test}=require('node:test');
const assert=require('node:assert/strict');
const {deadline}=require('../tools/fixture_deadline.cjs');
test('a never-settling operation rejects with its stage', {timeout:500}, async()=>{
  await assert.rejects(deadline('read body',new Promise(()=>{}),30), /read body timed out/);
});
test('successful operation returns actual result',async()=>{
  assert.equal(await deadline('read body',Promise.resolve(42),100),42);
});
test('failed operation preserves cause',async()=>{
  await assert.rejects(deadline('read body',Promise.reject(new Error('original')),100), /original/);
});
