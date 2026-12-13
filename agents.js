// Each route points to a connection the user chose in this tab. Neither model
// output nor a saved essay can introduce a destination, credential or new node.
const teamModels=[]
const assignments=new Map()
const planner={key:'plan',title:'AI orchestrator · plan'}
const finalizer={key:'final',title:'AI orchestrator · final review'}
const sameModel=(a,b)=>a&&a.base===b.base&&a.model===b.model&&a.key===b.key
const teamPool=()=>[connection,...teamModels]
const modelLabel=target=>target.model+' · '+new URL(target.base).host
const routeId=key=>assignments.get(key==='final'?'plan':key)??'0'
const coordinated=()=>routeId('plan')!=='off'

function clearTeam(){
  assignments.clear()
  teamModels.length=0
  $('teamRows').replaceChildren()
  $('teamDestinations').replaceChildren()
}
function addTeamModel(target,role){
  if(!session?.team||controller)throw Error('Open team setup before adding a model.')
  if(teamPool().some(t=>sameModel(t,target)))throw Error('This model is already available in the team.')
  teamModels.push(target)
  if(role){
    assignments.set(role.key,String(teamModels.length))
    if(role===planner)setTeamOrder(session)
    render()
    note('Assigned '+target.model+' to '+(role===planner?'the orchestrator':role.title)+'.')
  }else{
    drawTeam(session)
    note('Added '+target.model+'. Choose it for one or more roles below.')
  }
}
function agentTarget(node){
  const target=teamPool()[routeId(node.key)]
  if(!target)throw Error('Choose a model for '+node.title+'.')
  return target
}
function setTeamOrder(s){
  const roles=s.team.roles
  s.list=coordinated()?[planner,...roles,finalizer]:roles.slice()
}
function initTeam(s){
  s.team={roles:s.list,focus:new Map(),used:[]}
  setTeamOrder(s)
  $('teamDetails').open=false
}
$('addAgent').onclick=()=>openSettings('team')
$('resetTeam').onclick=()=>{
  if(controller||!session?.team||session.i)return
  clearTeam()
  setTeamOrder(session)
  note('Assignments reset. Only the main model is connected to this team.')
  render()
}
$('keepTeam').onclick=()=>{
  const s=session
  if(controller||!s?.team||s.list[s.i]!==finalizer)return
  s.list.pop()
  note('Kept the specialists’ draft. The orchestrator’s final review was skipped.')
  render()
}

function teamRequest(s,g){
  if(g===planner){
    const steps=s.team.roles.map(({key,title,task})=>({id:key,title,task}))
    const prompt=boundary+' You are the review orchestrator. Read the essay and choose the most useful order for the selected specialists. Give each a short, draft-specific focus consistent with its task and editing level. Include every provided id exactly once. Put voice before style when both are selected. Keep reader last when selected. Return ONLY a JSON object with one "steps" array. Each entry must have "id" and "focus" (1 to 500 characters). Do not rewrite the essay.'
    return [{role:'system',content:prompt},{role:'user',content:JSON.stringify({level:s.level,original:s.original,steps})}]
  }
  if(g===finalizer){
    const prompt=boundary+' You are the final review orchestrator. Compare the team draft with the original and reconcile the specialist notes. Retain only supported edits within the selected tasks and editing level. Restore any altered facts or quotes. Preserve unresolved questions in the note. For analysis-only reviews, keep the original intact. Return the full essay, then a separate line containing <<<NOTES>>> and a short explanation of your final decisions.'
    return [{role:'system',content:prompt},{role:'user',content:JSON.stringify({level:s.level,original:s.original,currentDraft:s.draft,priorNotes:s.notes})}]
  }
  return null
}

function acceptPlan(s,raw){
  const byId=new Map(s.team.roles.map(g=>[g.key,g]))
  const focus=new Map(),ordered=[]
  try{
    const json=raw.trim().replace(/^```(?:json)?\s*([\s\S]*?)\s*```$/i,'$1')
    const {steps}=JSON.parse(json)
    if(!Array.isArray(steps)||steps.length!==byId.size)throw Error()
    for(const item of steps){
      if(!byId.has(item.id)||typeof item.focus!=='string'||!item.focus.trim()||item.focus.length>500)throw Error()
      ordered.push(byId.get(item.id))
      focus.set(item.id,item.focus.trim())
      byId.delete(item.id)
    }
    const order=[...focus.keys()]
    if((focus.has('voice')&&focus.has('style')&&order.indexOf('style')<order.indexOf('voice'))||
       (focus.has('reader')&&order.at(-1)!=='reader'))throw Error()
  }catch{
    throw Error('Invalid plan. The orchestrator must return each selected role once with a short focus. Retry or choose fixed order.')
  }
  s.team.focus=focus
  s.list=[planner,...ordered,finalizer]
  s.notes.push({step:planner.title,note:ordered.map(g=>g.title).join(' → ')})
}

function modelPicker(s,g,locked){
  const select=document.createElement('select')
  select.id='agent-'+g.key
  if(g===planner)select.add(new Option('Off · fixed order','off'))
  teamPool().forEach((target,i)=>{
    const option=new Option(modelLabel(target),String(i))
    option.title=target.base
    select.add(option)
  })
  select.add(new Option('+ Add model…','add'))
  select.value=routeId(g.key)
  select.title=select.value==='off'?'Run specialists in the order shown':agentTarget(g).base
  select.disabled=locked
  select.onchange=()=>{
    if(controller||locked)return
    if(select.value==='add'){
      select.value=routeId(g.key)
      openSettings('team',g)
      return
    }
    assignments.set(g.key,select.value)
    if(g===planner)setTeamOrder(s)
    note('')
    render()
    $(select.id)?.focus({preventScroll:true})
  }
  return select
}
function teamText(tag,text,style){
  const el=document.createElement(tag)
  el.textContent=text
  if(style)el.className=style
  return el
}
function drawTeam(s){
  if(!s?.team||s.i>=s.list.length)return
  const busy=!!controller,lead=coordinated(),remaining=s.list.slice(s.i)
  const count=s.team.roles.length
  const next=remaining[0]
  $('teamFlow').replaceChildren()
  const parts=[[count+(count===1?' specialist':' specialists'),next!==planner&&next!==finalizer]]
  if(lead){parts.unshift(['Plan',next===planner]);parts.push(['Final review',next===finalizer])}
  for(const [title,active] of parts){
    if($('teamFlow').childElementCount)$('teamFlow').append('→')
    $('teamFlow').append(teamText('span',title,active?'live':''))
  }
  const routes=new Map()
  for(const g of remaining){
    const target=agentTarget(g)
    if(!routes.has(target))routes.set(target,[])
    routes.get(target).push(g.title)
  }
  const total=remaining.length
  $('teamCost').textContent=total+(total===1?' call':' calls')+' remaining · '+routes.size+(routes.size===1?' model':' models')+' · View destinations'
  $('teamDestinations').replaceChildren()
  for(const [target,titles] of routes){
    $('teamDestinations').append(teamText('p',target.model+' · '+target.base+' — '+titles.join(', ')))
  }
  $('current').textContent=(busy?'Running ':'Next ')+(s.i+1)+' / '+s.list.length+' · '+next.title+' · '+agentTarget(next).model
  $('auto').textContent=s.i?'Resume team':'Run team'
  $('previewStep').textContent='Preview & send one call'
  $('keepTeam').hidden=busy||next!==finalizer
  $('addAgent').disabled=busy
  $('resetTeam').hidden=busy||!!s.i||(!teamModels.length&&!assignments.size)
  $('teamRows').replaceChildren()
  for(const g of lead?s.list:[planner,...s.list]){
    const index=s.list.indexOf(g)
    const off=index<0,done=!off&&index<s.i,active=index===s.i
    const row=document.createElement('div')
    row.className='agentRow'+(g===planner||g===finalizer?' lead':'')+(done?' done':active?' active':'')
    const num=off?'–':done?'✓':String(index+1)
    const info=document.createElement('div')
    const heading=teamText(g===finalizer?'strong':'label',g===planner?'AI orchestrator':g===finalizer?'Final review':g.title)
    if(g!==finalizer)heading.htmlFor='agent-'+g.key
    info.append(heading)
    const hint=g===planner?(off?'Fixed order, no planning or final call.':'Orders the steps and briefs each agent.'):
      g===finalizer?'Reconciles the team’s edits.':s.team.focus.get(g.key)
    if(hint)info.append(teamText('small',hint))
    row.append(teamText('span',num,'agentNo'),info)
    row.append(g===finalizer?teamText('span',modelLabel(agentTarget(g)),'finalModel'):modelPicker(s,g,busy||done||(g===planner&&s.i>0)))
    $('teamRows').append(row)
  }
}
