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
    const flag=document.createElement('small')
    if(!result)label.textContent=text.trim()?'Awaiting analysis':'Empty draft'
    else if(result.fraction===null)label.textContent='Insufficient evidence to estimate a split.'
    else{
      const ai=Math.round(result.fraction*1000)/10,human=Math.round((100-ai)*10)/10
      const bar=document.createElement('div')
      bar.className='scorebar'
      bar.style.background='linear-gradient(to right,#a25121 '+ai+'%,#137462 '+ai+'%)'
      const first=document.createElement('span'),second=document.createElement('span')
      first.textContent=ai+'% AI-like'
      second.textContent=human+'% human-like'
      label.className='scorelabels'
      label.append(first,second)
      card.append(bar)
      if(result.low||text.trim().length<300)flag.textContent='Low confidence'+(text.trim().length<300?' · short passage':'')+'.'
    }
    card.append(label,flag)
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
  if(data?.verdict==='insufficient_text'||data?.ai_fraction===null)return {fraction:null}
  const fraction=data?.ai_fraction
  if(!Number.isFinite(fraction)||fraction<0||fraction>1)throw Error('Sapling did not return a valid text fraction. No estimate shown.')
  return {fraction,low:data.low_confidence===true}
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
