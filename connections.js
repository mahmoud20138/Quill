// Active credentials stay in memory. Endpoint changes invalidate credentials and model lists.
let connection=null, probing=null
const bridge=location.hostname==='127.0.0.1' && document.querySelector('meta[name="quill-bridge"]')?.content
const currentTarget=()=>connection?connection.model+' · '+connection.base:'No model selected'
function updateConnection(){
  $('connectLabel').textContent=connection?'Model settings':'Connect model'
  $('forget').hidden=!connection
  $('offlineChoice').hidden=!connection
  $('offlineOnly').checked=false
  total()
}
function configMessage(msg){$('connectionStatus').textContent=msg}
for(const name of Object.keys(providers))$('provider').add(new Option(name,name))
function updateKeyHint(){
  const configured=bridge&&$('provider').value==='Custom'&&
    $('base').value.trim().replace(/\/+$/,'')===document.querySelector('meta[name="quill-local-key-base"]')?.content
  $('token').placeholder=configured?'Using local launcher key':'Bearer token'
}
function resetEndpoint(){
  updateKeyHint()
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
function openSettings(){
  $('provider').value=connection?.provider||'Custom'
  $('provider').onchange()
  if(connection){
    $('base').value=connection.base
    $('model').value=connection.model
    $('token').value=connection.key
  }

  updateKeyHint()
  profiles()
  $('settings').showModal()
  $('settings').scrollTop=0
}
$('config').onclick=openSettings
$('cancelConfig').onclick=()=>$('settings').close()
$('settings').onclose=()=>{probing?.abort();$('token').value='';$('pass').value=''}
$('forget').onclick=()=>{clearActivity();connection=null;resetEndpoint();$('settings').close();updateConnection()}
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
    connection=readSettings()
    if(!streamPreferenceSet)$('streamReplies').checked=connection.base===providers.Custom
    updateConnection()
    $('settings').close()
    if(session)note('Model selected. Review the destination before running.')
  }
  catch(e){configMessage(e.message)}
}
async function probe(chat){
  if(probing)return
  const c=new AbortController()
  probing=c
  const controls=$('settings').querySelectorAll('input,select,button:not(#cancelConfig):not(#settingsActivity)')
  try{
    const target=readSettings(chat)
    controls.forEach(x=>x.disabled=true)
    configMessage(chat?'Testing model…':'Requesting model list…')
    const result=await callAPI(target,chat?[{role:'user',content:'Reply with OK.'}]:null,c,chat?'Test model':'Load models',false)
    if(c.signal.aborted)return
    if(chat)configMessage('Model replied successfully. Choose Use model to connect.')
    else{
      if(!Array.isArray(result?.data))throw Error('Unexpected model list. Enter the model ID manually.')
      const ids=[...new Set(result.data.map(x=>x?.id).filter(x=>typeof x==='string'&&x))].sort()
      if(!ids.length)throw Error('No models listed. Enter the model ID manually.')
      $('models').replaceChildren(...ids.map(id=>new Option(id,id)))
      if(ids.length===1)$('model').value=ids[0]
      configMessage(ids.length+' models listed. Choose a chat model in Model ID.')
    }
  }catch(e){configMessage(c.signal.aborted?'Test cancelled.':e.message)}
  finally{controls.forEach(x=>x.disabled=false);probing=null}
}
$('discover').onclick=()=>probe(false)
$('ping').onclick=()=>probe(true)
