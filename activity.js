// Model traffic is inspected in this tab only. Never capture headers or whole
// provider objects. Only public text, a safe request copy and selected stats go
// into the history. Review requests and API tests share the same transport.
const journal = []
let serial = 0, live = null, chosen = null, view = 'request', tick = null
let pendingSend = null, followLatest = true, sendingTest = false
const pretty = value => JSON.stringify(value, null, 2)
const seconds = ms => (ms/1000).toFixed(1)+' s'
const isRunning = () => Boolean(live || controller || loopJob || probing || sendingTest)
const elapsed = item => item.started == null ? '' : seconds((item.end ?? performance.now()) - item.started)

function mask(value,apiKey,partial=false){
  let text=String(value)
  const secrets=new Set([apiKey,bridge,$('detectorKey').value,$('token').value,connection?.key,...teamModels.map(t=>t.key)])
  for(const secret of secrets){
    if(!secret)continue
    // A credential echoed across two streaming events must stay out of the live preview.
    if(partial){
      const tail=text.slice(-secret.length)
      for(let i=tail.indexOf(secret[0]);i>=0;i=tail.indexOf(secret[0],i+1)){
        if(secret.startsWith(tail.slice(i))&&tail.length-i<secret.length){text=text.slice(0,i-tail.length);break}
      }
    }
    text=text.replaceAll(secret,'[redacted]')
  }
  return text.replace(/\bBearer\s+[^\s"',}]+/gi,'Bearer [redacted]')
    .replace(/\bsk-[A-Za-z0-9_-]{12,}/g,'[redacted]')
    .replace(/((?:api[_-]?key|access[_-]?token|authorization|password)["']?\s*[:=]\s*["']?)[^"'\s,}]+/gi,'$1[redacted]')
}
function visibleUsage(usage){
  const stats={}
  for(const key of ['prompt_tokens','completion_tokens','total_tokens']){
    const n=usage?.[key]
    if(Number.isSafeInteger(n)&&n>=0)stats[key]=n
  }
  return stats
}
function describe(item){
  return [item.title,item.phase,elapsed(item)].filter(Boolean).join(' · ')
}
function showStats(item){
  $('activityStats').textContent=[
    item.http?'HTTP '+item.http:'',elapsed(item),
    item.first!=null?'First text '+seconds(item.first):'',
    item.usage.prompt_tokens!=null?item.usage.prompt_tokens+' tokens in':'',
    item.usage.completion_tokens!=null?item.usage.completion_tokens+' tokens out':'',
    item.usage.total_tokens!=null?item.usage.total_tokens+' tokens total':'',
    item.finish?'Finish '+item.finish:''
  ].filter(Boolean).join(' · ')
}
function updateActivity(clockOnly=false){
  const last=journal.at(-1)
  $('activityCount').textContent=live?'…':last?String(journal.length):''
  $('openActivity').title=last?describe(last):'Inspect model requests and replies'
  $('activityCount').hidden=!last
  for(const id of ['reviewActivity','settingsActivity']){
    const button=$(id)
    button.hidden=!last
    if(last)button.textContent='LLM activity  ·  '+describe(last)+'   ↗'
  }
  if(!$('activity').open)return
  if(clockOnly===true){
    if(live&&chosen===live)showStats(live)
    return
  }
  const waiting=!!pendingSend
  const preview=waiting&&chosen===live
  $('requestList').disabled=journal.length<2
  $('sendPending').hidden=!waiting
  $('stopActivity').hidden=!live
  $('stopActivity').textContent=waiting?'Cancel request':chosen===live?'Stop':'Stop active call'
  $('closeActivity').textContent=waiting||sendingTest?'Cancel & close':'Close'
  $('clearActivity').disabled=!last||!!live
  $('activityEmpty').hidden=!!last
  $('traceBody').hidden=!last
  $('streamReplies').disabled=!!live&&!preview
  const standalone=!$('settings').open&&!$('review').open
  $('activityConnect').hidden=!standalone||!!connection
  $('promptBox').hidden=!standalone||!connection
  $('promptSend').disabled=isRunning()||!connection||!$('customPrompt').value.trim()
  $('promptRoute').textContent=connection?'Sends only this message to '+mask(currentTarget())+'. Charges may apply.':'Connect a model in Model settings first.'
  if(!chosen)return
  const item=chosen
  if($('activityPhase').textContent!==item.phase)$('activityPhase').textContent=item.phase
  $('activityPhase').dataset.state=item.state
  showStats(item)
  $('traceEndpoint').textContent=item.endpoint
  $('traceModel').textContent=[item.time,item.provider,item.model,item.stream?'Streaming requested':'',bridge?'Local launcher':'Direct'].filter(Boolean).join(' · ')
  if($('traceError').textContent!==(item.error||''))$('traceError').textContent=item.error||''
  $('traceError').hidden=!item.error
  $('sendPending').textContent=preview?'Send request':'Back to preview'
  $('showReply').disabled=preview
  $('showRequest').setAttribute('aria-pressed',String(view==='request'))
  $('showReply').setAttribute('aria-pressed',String(view==='reply'))
  const code=$('asJSON').checked
  let content
  if(view==='request'){
    content=!item.body?'GET request · no message body':code?pretty(item.body):
      item.body.messages.map(m=>m.role.toUpperCase()+'\n'+m.content).join('\n\n')
  }else{
    const data={content:item.output,finish_reason:item.finish,usage:item.usage,error:item.error||undefined}
    content=code?pretty(data):item.output||item.error||(item.state==='cancelled'?'Request cancelled.':'Waiting for the model…')
  }
  const box=$('traceText')
  if(box.textContent!==content){
    const bottom=box.scrollHeight-box.scrollTop-box.clientHeight<36
    box.textContent=content
    if(view==='reply'&&bottom&&item.state==='active')box.scrollTop=box.scrollHeight
  }
  $('charCount').textContent=content.length.toLocaleString()+' characters'
}
function listActivity(){
  $('requestList').replaceChildren(...journal.slice().reverse().map(it=>new Option('#'+it.id+'  '+it.title+(it===chosen?'':' · '+it.phase),String(it.id))))
  if(chosen)$('requestList').value=String(chosen.id)
  updateActivity()
}
function chooseItem(item,part){
  chosen=item
  view=part
  $('traceText').textContent=''
  $('copyResult').textContent=''
  listActivity()
  $('traceText').scrollTop=0
}
function openActivity(){
  if(!$('activity').open){
    $('activity').showModal()
    followLatest=true
    const item=journal.at(-1)
    chooseItem(item||null,item&&(item.started!=null||item.error)?'reply':'request')
    $('activity').scrollTop=0
  }else updateActivity()
}
function clearActivity(){
  if(live)return
  journal.length=0
  $('customPrompt').value=''
  for(const id of ['activityStats','traceEndpoint','traceModel','traceError','traceText','charCount','copyResult']){
    $(id).textContent=''
  }
  chooseItem(null,'request')
}
for(const id of ['openActivity','reviewActivity','settingsActivity'])$(id).onclick=openActivity
$('activityConnect').onclick=()=>{$('activity').close();openSettings()}
$('closeActivity').onclick=()=>$('activity').close()
$('activity').addEventListener('close',()=>{
  if(pendingSend||sendingTest)live?.cancel()
  $('traceText').textContent=''
  $('customPrompt').value=''
  $('promptBox').open=false
})
$('requestList').onchange=()=>{
  const item=journal.find(x=>String(x.id)===$('requestList').value)
  if(!item)return
  followLatest=item===journal.at(-1)
  chooseItem(item,item.started!=null||item.error?'reply':'request')
}
$('showRequest').onclick=()=>chooseItem(chosen,'request')
$('showReply').onclick=()=>chooseItem(chosen,'reply')
$('asJSON').onchange=()=>chooseItem(chosen,view)
$('clearActivity').onclick=clearActivity
$('stopActivity').onclick=()=>live?.cancel()
$('sendPending').onclick=()=>{
  if(!pendingSend)return
  if(chosen===live)pendingSend()
  else{followLatest=true;chooseItem(live,'request')}
}
$('copyTrace').onclick=async()=>{
  try{
    await navigator.clipboard.writeText($('traceText').textContent)
    $('copyResult').textContent='Copied'
  }catch{
    const range=document.createRange()
    range.selectNodeContents($('traceText'))
    const sel=window.getSelection()
    sel.removeAllRanges()
    sel.addRange(range)
    $('copyResult').textContent='Selected · copy manually'
  }
}
$('customPrompt').oninput=updateActivity
$('promptSend').onclick=async()=>{
  const text=$('customPrompt').value.trim()
  if(isRunning()||!connection||!text)return
  sendingTest=true
  followLatest=true
  const job=new AbortController()
  try{
    await callAPI(connection,[{role:'user',content:text}],job,'Custom prompt',false)
  }catch{ /* The inspector displays the error beside the request. */ }
  finally{sendingTest=false;updateActivity()}
}
$('streamReplies').onchange=()=>{
  if(!pendingSend)return
  live.stream=live.body.stream=$('streamReplies').checked
  updateActivity()
}
$('pauseToggle').onchange=()=>{$('pauseReview').checked=$('pauseToggle').checked;total()}
$('pauseReview').onchange=()=>{$('pauseToggle').checked=$('pauseReview').checked;total()}

function startRecord(target,body,job,title){
  if(live)throw Error('A model request is already in progress.')
  const clean=x=>mask(x,target.key)
  const item={
    id:++serial,title,provider:target.provider,time:new Date().toLocaleTimeString(),
    model:body?clean(target.model):'',
    endpoint:(body?'POST ':'GET ')+clean(target.base)+(body?'/chat/completions':'/models'),
    body:body?{model:clean(body.model),stream:body.stream,messages:body.messages.map(m=>({role:m.role,content:clean(m.content)}))}:null,
    stream:!!body?.stream,phase:'Ready',state:'active',output:'',usage:{},cancel:()=>job.abort()
  }
  live=item
  journal.push(item)
  if(journal.length>20)journal.shift()
  if(followLatest||!$('activity').open||!journal.includes(chosen))chooseItem(item,'request')
  else listActivity()
  if(sendingTest&&$('activity').open&&$('traceText').getBoundingClientRect().bottom>window.innerHeight){
    $('traceBody').scrollIntoView({block:'start'})
  }
  tick=setInterval(()=>updateActivity(true),300)
  return item
}
function approveRequest(item,signal){
  return new Promise((resolve,reject)=>{
    const abort=()=>{
      pendingSend=null
      reject(new DOMException('Cancelled before sending.','AbortError'))
    }
    if(signal.aborted){abort();return}
    signal.addEventListener('abort',abort,{once:true})
    pendingSend=()=>{
      signal.removeEventListener('abort',abort)
      pendingSend=null
      resolve()
    }
    item.phase='Preview · not sent'
    followLatest=true
    chooseItem(item,'request')
    openActivity()
    $('activity').scrollTop=0
    $('showRequest').focus({preventScroll:true})
  })
}
function finishRecord(item,state,phase,error=''){
  clearInterval(tick)
  item.end=performance.now()
  item.state=state
  item.phase=phase
  item.error=error
  delete item.cancel
  live=null
  pendingSend=null
  listActivity()
}
function flagResponse(job,error){
  const item=journal.at(-1)
  if(!item||item.id!==job.traceId||item.state!=='done')return
  item.phase='Review needed'
  item.error=error
  item.state='error'
  listActivity()
}
