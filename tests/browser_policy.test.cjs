const {test}=require('node:test');
const assert=require('node:assert/strict');
const {selectProfile,selectMode}=require('../tools/browser_policy.cjs');
const main='refs/heads/main';
const owner=350548397;
const issue=(title,user=owner,sender=owner)=>({action:'opened',issue:{title,user:{id:user}},sender:{id:sender}});

test('known profile selects only its registered URL',()=>{
  assert.deepEqual(selectProfile('example'),{id:'example',url:'https://example.com/'});
  assert.deepEqual(selectProfile('time-ledger'),{id:'time-ledger',url:'https://time-ledger.kettle1771104.workers.dev/'});
});
test('unknown or missing profile never falls back to all targets',()=>{
  for(const id of [undefined,'','all','constructor','__proto__','EXAMPLE','https://example.com/','example; echo hi']) assert.throws(()=>selectProfile(id), /Unknown browser profile/);
});
test('owner requests distinguish local from one public profile',()=>{
  assert.equal(selectMode('issues',issue('[work-repo] browser-smoke'),main),'local');
  assert.equal(selectMode('issues',issue('[work-repo] browser-probe example'),main),'example');
  assert.equal(selectMode('issues',issue('[work-repo] browser-probe time-ledger'),main),'time-ledger');
});
test('issue requests require exact title and both trusted IDs',()=>{
  const title='[work-repo] browser-probe example';
  for(const event of [issue(title,1),issue(title,owner,1),issue(title, String(owner)),issue(title+' '),issue(title.toUpperCase()),issue('[work-repo] browser-probe https://example.com/'), {...issue(title),action:'edited'}, {},null]) assert.equal(selectMode('issues',event,main),'none');
});
test('push and dispatch are limited to main; no external profiles run implicitly',()=>{
  assert.equal(selectMode('push',{},main),'regression');
  assert.equal(selectMode('workflow_dispatch',{},main),'local');
  assert.equal(selectMode('push',{},'refs/heads/other'),'none');
  assert.equal(selectMode('workflow_dispatch',{},'refs/tags/v1'),'none');
  assert.equal(selectMode('pull_request',{},main),'none');
});
