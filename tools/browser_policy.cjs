'use strict';
const profiles=new Map([
  ['example',{id:'example',url:'https://example.com/'}],
  ['time-ledger',{id:'time-ledger',url:'https://time-ledger.kettle1771104.workers.dev/'}],
]);
const owner=350548397;
const commands=new Map([
  ['[work-repo] browser-smoke','local'],
  ['[work-repo] browser-probe example','example'],
  ['[work-repo] browser-probe time-ledger','time-ledger'],
]);
function selectProfile(id){
  if(!profiles.has(id)) throw new Error('Unknown browser profile');
  return {...profiles.get(id)};
}
function selectMode(eventName,event,ref){
  if(eventName==='pull_request'){
    const p=event?.pull_request, repo='kettle1771104-cmyk/work-repo';
    return ['opened','synchronize','reopened'].includes(event?.action) &&
      Number.isSafeInteger(event?.number) && event.number>0 && ref==='refs/pull/'+event.number+'/merge' &&
      event?.sender?.id===owner && p?.user?.id===owner && p?.head?.repo?.full_name===repo &&
      p?.base?.repo?.full_name===repo && p?.base?.ref==='main' ? 'local' : 'none';
  }
  if(ref!=='refs/heads/main') return 'none';
  if(eventName==='push') return 'regression';
  if(eventName==='workflow_dispatch') return 'local';
  if(eventName!=='issues'||event?.action!=='opened'||event?.issue?.user?.id!==owner||event?.sender?.id!==owner) return 'none';
  return commands.get(event.issue.title)??'none';
}
if(require.main===module){
  const fs=require('node:fs');
  const event=JSON.parse(fs.readFileSync(process.env.GITHUB_EVENT_PATH,'utf8'));
  const mode=selectMode(process.env.GITHUB_EVENT_NAME,event,process.env.GITHUB_REF);
  fs.appendFileSync(process.env.GITHUB_OUTPUT,'mode='+mode+'\n');
  console.log('Browser request mode: '+mode);
}
module.exports={selectProfile,selectMode};
