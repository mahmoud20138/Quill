// An opt-in run works on the revision only. Never apply a result to the editor automatically.
let loopJob=null
function loopBudget(){
  const n=Number($('roundLimit').value)
  const extra=scanCache.has($('after').value)?0:1
  const sample=selected().some(([k])=>['voice','style'].includes(k))&&$('sample').value.trim()
  $('loopInfo').textContent='Up to '+n+' editing calls ('+currentTarget()+') and '+(n+extra)+' Sapling scans. The editor receives the original, best draft'+(sample?' and your writing sample':'')+'. Sapling receives unscored revisions. Charges may apply.'
  $('loopConnect').textContent=connection?'Change model':'Connect model'
  $('startLoop').disabled=!!loopJob||!!scanController||!connection
}
function setRunning(on){
  for(const id of ['loopConnect','roundLimit','goal','detectorKey','apply','resetBase','after','scan'])$(id).disabled=on
  for(const b of document.querySelectorAll('#editList button,#versions button'))b.disabled=on
  $('stopLoop').hidden=!on
  if(!on&&session){drawScores();$('apply').disabled=!$('after').value.trim()||$('after').value===d.value}
  loopBudget()
}
function clearLoop(){
  loopJob?.abort()
  loopJob=null
  $('versions').replaceChildren()
  $('loopStatus').textContent=''
  $('loopBox').open=false
  setRunning(false)
}
$('review').addEventListener('close',clearLoop)
$('loopConnect').onclick=openSettings
$('loopBox').ontoggle=loopBudget
$('settings').addEventListener('close',loopBudget)
$('roundLimit').onchange=loopBudget
$('stopLoop').onclick=()=>{
  loopJob?.abort()
  $('loopStatus').textContent='Stopped. Submitted calls may still be billed.'
}
function unflaggedPercent(result){
  if(!result||result.fraction===null)return null
  return (1-result.fraction)*100
}
function previewVersion(text){
  $('after').value=text
  reviewWarning()
  showComparison()
}
function roundSummary(result){
  return detectorPercent(1-result.fraction)+' unflagged'+(result.score===null?'':' · document AI score '+detectorPercent(result.score))
}
function recordRound(label,text,description){
  const row=document.createElement('div'),summary=document.createElement('span')
  row.className='row'
  summary.textContent=label+' · '+description
  row.append(summary)
  if(text){
    const button=document.createElement('button')
    button.textContent='Preview'
    button.disabled=!!loopJob
    button.onclick=()=>{
      if(loopJob)return
      previewVersion(text)
      $('loopStatus').textContent='Previewing '+label.toLowerCase()+'. Check the changes before applying.'
    }
    row.append(button)
  }
  $('versions').append(row)
}
function loopMessages(original,best,round){
  const tasks=[
    'Clarify the argument. Replace generic setup with direct claims already supported by the draft.',
    'Read for rhythm and continuity. Revise awkward transitions and repetitive sentence structures.',
    'Prioritize the author’s own phrasing. Remove redundancy without losing examples, qualifications or personal details.',
    'Check paragraph flow and whether the evidence connects clearly to each claim.',
    'Read as a final copy editor. Fix remaining ambiguity and preserve the author’s register.'
  ]
  const sample=selected().some(([k])=>['voice','style'].includes(k))?$('sample').value:''
  return [{role:'system',content:boundary+' Editing level: '+$('mode').value+'. '+tasks[round]+
    ' Return only the complete edited essay. Keep all quotations, numbers and citation markers verbatim. Do not introduce typos or distort facts. If no useful change is warranted, return the draft unchanged.'},
    {role:'user',content:JSON.stringify({original,currentDraft:best,authorSamples:sample})}]
}
async function loopScan(text,key,signal){
  if(scanCache.has(text))return scanCache.get(text)
  const result=await detectText(text,key,signal)
  if(signal.aborted)throw Error('Cancelled')
  scanCache.set(text,result)
  return result
}
function confidenceIssue(text,result){
  if(result.fraction===null)return 'No reliable percentage available.'
  if(result.low||text.trim().length<500)return 'Low confidence. Use a longer passage and review manually.'
  return ''
}
$('startLoop').onclick=async()=>{
  if(loopJob||scanController||!session||!connection)return
  const output=$('loopStatus'),key=$('detectorKey').value.trim()
  const start=$('after').value,original=session.original,target=connection
  const goal=Number($('goal').value),limit=Number($('roundLimit').value)
  if(!$('goal').checkValidity()||!Number.isInteger(goal)||goal<1||goal>100||!Number.isInteger(limit)||limit<1||limit>5){
    output.textContent='Choose a target from 1 to 100 and a limit from 1 to 5.';return
  }
  if(!key||/[^!-~]/.test(key)){output.textContent='Enter your Sapling API key above.';return}
  if(start.trim().length<500||start.length>200000){output.textContent='Use 500 to 200,000 characters for automatic review.';return}
  if(protectedText(original)!==protectedText(start)){output.textContent='Check changed numbers, quotations or citations before starting. Restore them or use a verified draft as your original.';return}
  clearTimeout(pendingDiff)
  const job=new AbortController(),signal=job.signal,seen=new Set([start])
  loopJob=job
  $('versions').replaceChildren()
  setRunning(true)
  let best=start,high=null,stale=0
  try{
    output.textContent='Checking the current revision…'
    const initial=await loopScan(start,key,signal)
    if(signal.aborted)return
    high=unflaggedPercent(initial)
    const issue=confidenceIssue(start,initial)
    if(issue){output.textContent=issue;return}
    recordRound('Starting draft',start,roundSummary(initial))
    if(high>=goal){output.textContent='Already at target. No edits requested.';return}
    for(let i=0;i<limit;i++){
      const label='Round '+(i+1)
      output.textContent=label+' of '+limit+' · editing…'
      const data=await callAPI(target,loopMessages(original,best,i),job,'Auto review · round '+(i+1)+'/'+limit)
      if(signal.aborted)return
      const choice=data.choices[0],candidate=choice.message.content.trim()
      if(choice.finish_reason&&choice.finish_reason!=='stop')throw Error('The model did not finish normally. Check its output limit.')
      if(seen.has(candidate)){output.textContent='Stopped because the model repeated a draft.';return}
      seen.add(candidate)
      const ratio=candidate.length/start.length
      if(protectedText(original)!==protectedText(candidate)||ratio<0.7||ratio>1.3||candidate.length>200000||candidate.length<500){
        recordRound(label,null,'Skipped · changed protected details or length too much')
        stale++
      }else{
        output.textContent=label+' of '+limit+' · checking the revision…'
        const result=await loopScan(candidate,key,signal)
        if(signal.aborted)return
        const warning=confidenceIssue(candidate,result)
        if(warning){output.textContent=warning;return}
        const score=unflaggedPercent(result)
        recordRound(label,candidate,roundSummary(result))
        if(score>high){best=candidate;high=score;stale=0}
        else stale++
        if(high>=goal){output.textContent='Target reached.';return}
      }
      if(stale>=2){output.textContent='Stopped after two rounds without improvement.';return}
    }
    output.textContent='Round limit reached.'
  }catch(e){
    if(!signal.aborted)output.textContent='Stopped. '+e.message
  }finally{
    if(loopJob===job){
      loopJob=null
      if($('versions').children.length){
        previewVersion(best)
        output.textContent+=' Best estimate: '+detectorPercent(1-scanCache.get(best).fraction)+' unflagged. Verify meaning before applying.'
      }
      setRunning(false)
    }
  }
}
