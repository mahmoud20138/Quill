// Only an explicit button press sends text. Cache results for this review only.
let scanController=null,scanSession=null,lastPair=[]
const scanCache=new Map()
function scanTexts(){
  const original=session.original,revised=$('after').value
  return original===revised?[['Draft',original]]:[['Original',original],['Revised',revised]]
}
function cancelScan(){
  scanController?.abort()
  scanController=null
  $('scan').disabled=false
  $('cancelScan').hidden=true
  $('scanMessage').textContent=''
}
function detectorPercent(value){
  if(value>0&&value<0.0005)return '<0.1%'
  if(value<1&&value>=0.9995)return '>99.9%'
  return Math.round(value*1000)/10+'%'
}
function diagnosticCard(card,result){
  const summary=document.createElement('div')
  summary.className='docScore'
  summary.textContent='Document AI score · '+(result.score===null?'unavailable':detectorPercent(result.score))
  if(result.verdict)summary.textContent+=' · '+result.verdict
  card.append(summary)
  if(result.low){
    const warning=document.createElement('small')
    warning.textContent='Low confidence'+(result.reasons.length?' · '+result.reasons.join(', '):'')+'. Review manually.'
    card.append(warning)
  }
  const details=document.createElement('details'),title=document.createElement('summary'),values=document.createElement('div')
  title.textContent='Detector details'
  values.textContent=['Sapling model: '+(result.version||'unspecified'),
    'Document score: '+(result.score??'unavailable'),
    'Flagged fraction: '+(result.fraction??'unavailable'),
    'Checked at '+result.time+' · reused until the draft changes'].join(' · ')
  details.append(title,values)
  return details
}
function drawScores(){
  const rows=scanTexts(),panel=$('percentages')
  panel.replaceChildren()
  const pending=rows.filter(([,t])=>t.trim()&&!scanCache.has(t))
  $('scan').textContent=pending.length?'Send '+pending.length+' draft'+(pending.length===1?'':'s')+' to Sapling':'Analysis complete'
  $('scan').disabled=!!scanController||!!loopJob||!pending.length
  loopBudget()
  for(const [title,text] of rows){
    const result=scanCache.get(text)
    const card=document.createElement('div')
    card.className='scorecard'
    const heading=document.createElement('strong')
    heading.textContent=title
    card.append(heading)
    const label=document.createElement('div')
    const details=result?diagnosticCard(card,result):null
    if(!result)label.textContent=text.trim()?'Awaiting analysis':'Empty draft'
    else if(result.fraction===null)label.textContent='Insufficient evidence to estimate a split.'
    else{
      const ai=result.fraction*100
      const bar=document.createElement('div')
      bar.className='scorebar'
      bar.style.background='linear-gradient(to right,#a25121 '+ai+'%,#137462 '+ai+'%)'
      const first=document.createElement('span'),second=document.createElement('span')
      first.textContent=detectorPercent(result.fraction)+' flagged'
      second.textContent=detectorPercent(1-result.fraction)+' unflagged'
      label.className='scorelabels'
      label.append(first,second)
      card.append(bar)

    }
    card.append(label)
    if(details)card.append(details)
    panel.append(card)
  }
}
function refreshScan(){
  if(scanSession!==session){
    scanSession=session
    scanCache.clear()
    $('detector').open=false
    $('detectorKey').value=''
  }
  const pair=[session.original,$('after').value]
  if(lastPair[0]===pair[0]&&lastPair[1]===pair[1])return
  lastPair=pair
  cancelScan()
  drawScores()
}
$('review').addEventListener('close',()=>{
  cancelScan()
  scanSession=null
  lastPair=[]
  scanCache.clear()
  $('detectorKey').value=''
})
$('cancelScan').onclick=()=>{cancelScan();drawScores();$('scanMessage').textContent='Stopped. Submitted requests may still be billed.'}
$('detectDraft').onclick=()=>{
  if(!valid())return
  $('compare').click()
  $('detector').open=true
  $('detector').scrollIntoView({block:'nearest'})
}
async function detectText(text,key,signal){
  const headers={'Content-Type':'application/json',Authorization:'Bearer '+key}
  if(bridge)headers['X-Quill-Bridge']=bridge
  const endpoint=bridge?'/api/detect':'https://api.sapling.ai/api/v1/aidetect'
  let response
  try{
    response=await fetch(endpoint,{method:'POST',credentials:'omit',redirect:'error',referrerPolicy:'no-referrer',
      cache:'no-store',headers,signal,body:JSON.stringify({text,zero_retention:true,sent_scores:false})})
  }catch{throw Error('Cannot reach Sapling. Check your network or use the Quill launcher.')}
  if(!response.ok){
    const errors={401:'Check your Sapling key.',403:'Check detector access and key permissions.',429:'Check the Sapling rate limit or quota.',413:'Try a shorter passage.'}
    throw Error('Sapling HTTP '+response.status+'. '+(errors[response.status]||'No estimate available.'))
  }
  const data=await response.json().catch(()=>null)
  const valid=x=>Number.isFinite(x)&&x>=0&&x<=1
  const insufficient=data?.verdict==='insufficient_text'
  const score=valid(data?.score)&&!insufficient?data.score:null
  const fraction=valid(data?.ai_fraction)&&!insufficient?data.ai_fraction:null
  if(!insufficient&&data?.ai_fraction!==null&&fraction===null&&score===null)
    throw Error('Sapling returned no valid scores. No estimate shown.')
  const reasons=new Set()
  const codes=Array.isArray(data?.low_confidence_reasons)?data.low_confidence_reasons:[]
  if(codes.includes('short_text')||Array.from(text.trim()).length<500)reasons.add('short passage')
  if(codes.includes('list_format'))reasons.add('list format')
  const verdict=['ai','human','mixed'].includes(data?.verdict)?data.verdict.toUpperCase():''
  return {fraction,score,verdict,low:data?.low_confidence===true||codes.length>0||reasons.size>0,
    reasons:[...reasons],version:typeof data?.version==='string'?data.version.slice(0,64):'',
    time:new Date().toLocaleTimeString()}
}
$('scan').onclick=async()=>{
  const key=$('detectorKey').value.trim()
  const msg=$('scanMessage')
  if(!key||/[^!-~]/.test(key)){msg.textContent='Enter a valid Sapling API key first.';return}
  const items=scanTexts().filter(([,text])=>text.trim()&&!scanCache.has(text))
  if(items.some(([,text])=>text.length>200000)){msg.textContent='Limit each draft to 200,000 characters.';return}
  if(scanController||!items.length)return
  const c=new AbortController()
  scanController=c
  $('scan').disabled=true
  loopBudget()
  $('cancelScan').hidden=false
  try{
    for(const [label,text] of items){
      msg.textContent='Checking '+label.toLowerCase()+'…'
      const result=await detectText(text,key,c.signal)
      if(scanController!==c)return
      scanCache.set(text,result)
      drawScores()
    }
    msg.textContent='Analysis complete.'
  }catch(e){if(scanController===c)msg.textContent=e.message}
  finally{if(scanController===c){scanController=null;$('cancelScan').hidden=true;drawScores()}}
}
