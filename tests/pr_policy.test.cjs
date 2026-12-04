const {test}=require('node:test');
const assert=require('node:assert/strict');
const {selectMode}=require('../tools/browser_policy.cjs');
const repo='kettle1771104-cmyk/work-repo', owner=350548397;
const prEvent=()=>({action:'synchronize',number:45,sender:{id:owner},pull_request:{user:{id:owner},head:{repo:{full_name:repo}},base:{ref:'main',repo:{full_name:repo}}}});
const ref='refs/pull/45/merge';
test('owner same-repo PR runs only fixed local fixtures',()=>assert.equal(selectMode('pull_request',prEvent(),ref),'local'));
test('untrusted or mismatched PR context never runs',()=>{
  for(const change of [e=>e.sender.id=1,e=>e.pull_request.user.id=1,e=>e.pull_request.head.repo.full_name='fork/repo',e=>e.pull_request.base.repo.full_name='other/repo',e=>e.pull_request.base.ref='topic',e=>e.action='closed',e=>e.number='45',e=>e.number=46]){
    const e=prEvent();change(e);assert.equal(selectMode('pull_request',e,ref),'none');
  }
  assert.equal(selectMode('pull_request',prEvent(),'refs/heads/main'),'none');
  assert.equal(selectMode('pull_request_target',prEvent(),ref),'none');
});
