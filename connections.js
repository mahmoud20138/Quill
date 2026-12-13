// Active credentials stay in memory. Endpoint changes invalidate credentials and model lists.
let connection=null, probing=null, teamSetup=null
const bridge=location.hostname==='127.0.0.1' && document.querySelector('meta[name="quill-bridge"]')?.content
const currentTarget=()=>connection?connection.model+' · '+connection.base:'No model selected'
function updateConnection(){
  $('connection').textContent=currentTarget()
  total()
  $('config').textContent=connection?'● Model settings':'Model settings'
  $('forget').hidden=!connection
  $('previewStep').hidden=!connection
  $('change').hidden=!connection||!!session?.team
  $('destination').textContent=currentTarget()
  $('quickTarget').textContent=connection?' Sends essay and optional sample to '+new URL(connection.base).host+'. Charges may apply.':''
  const left=session?.list?.length-session?.i||1
  $('auto').textContent=connection?'Run '+left+(left===1?' step':' steps'):'Connect model'
}
function configMessage(msg){$('connectionStatus').textContent=msg}
for(const name of Object.keys(providers))$('provider').add(new Option(name,name))
function resetEndpoint(){
  $('token').value=''
  $('model').value=''
  $('models').replaceChildren()
  configMessage('')
}
$('provider').onchange=()=>{
  $('base').value=providers[$('provider').value]
  $('base').readOnly=$('provider').value!=='Custom'
  $('baseField').hidden=$('base').readOnly
  $('routeInfo').textContent=$('base').readOnly?$('base').value:(bridge?'Local launcher · use a loopback port.':'Use a trusted HTTPS or loopback server.')
  resetEndpoint()
}
$('base').oninput=resetEndpoint
$('token').oninput=()=>{configMessage('');$('models').replaceChildren()}
$('model').oninput=()=>configMessage('')
function openSettings(purpose,role=null){
  const adding=purpose==='team'
  teamSetup=adding?{role}:null
  $('teamSettingsHint').hidden=!adding
  $('settingsTitle').textContent=adding?(role?'Add model for '+(role===planner?'orchestrator':role.title):'Add a team model'):'Model settings'
  $('useConfig').textContent=adding?'Add to team':'Use model'
  $('forget').hidden=adding||!connection
  $('provider').value=connection?.provider||'LM Studio'
  $('provider').onchange()
  if(connection){
    $('base').value=connection.base
    $('model').value=connection.model
    $('token').value=connection.key
  }

  profiles()
  $('settings').showModal()
  $('settings').scrollTop=0
}
$('config').onclick=openSettings
$('change').onclick=openSettings
$('cancelConfig').onclick=()=>$('settings').close()
$('settings').onclose=()=>{
  if($('settings').open)return
  teamSetup=null
  probing?.abort()
  $('token').value=''
  $('pass').value=''
}
$('forget').onclick=()=>{clearActivity();clearTeam();connection=null;resetEndpoint();$('settings').close();updateConnection()}
function readSettings(needModel=true){
  let url
  try{url=new URL($('base').value.trim())}catch{throw Error('Enter an API base URL including http:// or https://.')}
  const local=['127.0.0.1','localhost','[::1]'].includes(url.hostname)
  if(url.protocol!=='https:'&&!(local&&url.protocol==='http:'))throw Error('Use HTTPS for remote endpoints or HTTP on loopback.')
  if(url.username||url.password||url.search||url.hash)throw Error('Remove credentials, query parameters and fragments from the URL.')
  const base=url.href.replace(/\/+$/,'').replace(/\/(chat\/completions|models)$/,'')
  const model=$('model').value.trim(),key=$('token').value.trim()
  if(/[^!-~]/.test(key))throw Error('Remove spaces, line breaks or invalid characters from the API key.')
  if(!local&&!key&&$('provider').value!=='Custom')throw Error('Enter your provider API key.')
  if(needModel&&!model)throw Error('Choose a model or type its exact ID.')
  if(bridge&&local&&(!url.port||!['','/v1'].includes(new URL(base).pathname.replace(/\/+$/,''))))throw Error('Local launcher requires a port and an empty path or /v1.')
  if(bridge&&!local&&!Object.values(providers).some(v=>v.replace(/\/+$/,'')===base))
    throw Error('For a custom HTTPS provider, open index.html directly.')
  return {provider:$('provider').value,base,model,key}
}
$('useConfig').onclick=()=>{
  try{
    const target=readSettings()
    if(teamSetup){
      addTeamModel(target,teamSetup.role)
    }else{
      if(!sameModel(connection,target))clearTeam()
      connection=target
      updateConnection()
      if(!session)selectPanel(true)
      else note('Model selected. Review the destination before running.')
    }
    $('settings').close()
  }
  catch(e){configMessage(e.message)}
}
async function probe(chat){
  if(probing)return
  const c=new AbortController()
  probing=c
  const timer=setTimeout(()=>c.abort(),180000)
  const controls=$('settings').querySelectorAll('input,select,button:not(#cancelConfig):not(#settingsActivity)')
  try{
    const target=readSettings(chat)
    controls.forEach(x=>x.disabled=true)
    configMessage(chat?'Testing model…':'Requesting model list…')
    const result=await callAPI(target,chat?[{role:'user',content:'Reply with OK.'}]:null,c,chat?'Test model':'Load models',false)
    if(c.signal.aborted)return
    if(chat)configMessage('Model replied successfully. Choose '+$('useConfig').textContent+' to connect.')
    else{
      if(!Array.isArray(result?.data))throw Error('Unexpected model list. Enter the model ID manually.')
      const ids=[...new Set(result.data.map(x=>x?.id).filter(x=>typeof x==='string'&&x))].sort()
      if(!ids.length)throw Error('No models listed. Enter the model ID manually.')
      $('models').replaceChildren(...ids.map(id=>new Option(id,id)))
      if(ids.length===1)$('model').value=ids[0]
      configMessage(ids.length+' models listed. Choose a chat model in Model ID.')
    }
  }catch(e){configMessage(c.signal.aborted?'Test cancelled or timed out.':e.message)}
  finally{clearTimeout(timer);controls.forEach(x=>x.disabled=false);probing=null}
}
$('discover').onclick=()=>probe(false)
$('ping').onclick=()=>probe(true)
$('run').onclick=async()=>{
  if($('workflow').value==='full')return fullReview()
  if(!connection){openSettings();return}
  if($('workflow').value==='team')return fullReview(true)
  if(!valid())return
  const picks=selected()
  if(!picks.length){$('msg').textContent='Select a review step first.';return}
  const target=connection,c=new AbortController()
  const s={original:d.value,draft:d.value,notes:[],list:[{key:'quick',title:'Quick AI edit'}],i:0}
  session=s
  controller=c
  $('reviewTitle').textContent='Quick edit'
  $('overview').textContent='Quick edit · '+currentTarget()
  $('inventory').replaceChildren()
  $('imports').replaceChildren()
  $('work').hidden=true
  $('review').showModal()
  note('One editing request. Open LLM activity for details.')
  try{
    const sample=picks.some(([k])=>['voice','style'].includes(k))?$('sample').value:''
    const messages=[{role:'system',content:boundary+'\n'+picks.map(x=>x[2]).join('\n')+'\nEditing level: '+$('mode').value+'. Return only the complete revised essay. No commentary or markdown fences.'},{role:'user',content:JSON.stringify({draft:s.original,sample})}]
    const result=await callAPI(target,messages,c,'Quick edit')
    if(session!==s||c.signal.aborted)return
    const choice=result.choices[0]
    s.draft=choice.message.content.trim()
    s.notes.push({step:'Quick edit',note:'Used the selected summaries in one request.'})
    s.i=1
    $('work').hidden=false
    note('')
    render()
  }catch(e){if(session===s)note(e.message+' Your draft is unchanged.')}
  finally{if(controller===c)controller=null}
}
