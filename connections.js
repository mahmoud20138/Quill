// Active credentials stay in memory. Endpoint changes invalidate credentials and model lists.
let connection=null, probing=null
const bridge=location.hostname==='127.0.0.1' && document.querySelector('meta[name="quill-bridge"]')?.content
const currentTarget=()=>connection?connection.model+' · '+connection.base:'No model selected'
function updateConnection(){
  $('connection').textContent=currentTarget()
  total()
  $('config').textContent=connection?'● Model settings':'Model settings'
  $('forget').hidden=!connection
  $('change').hidden=!connection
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
function openSettings(){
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
$('settings').onclose=()=>{probing?.abort();$('token').value='';$('pass').value=''}
$('forget').onclick=()=>{connection=null;resetEndpoint();$('settings').close();updateConnection()}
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
  try{connection=readSettings();updateConnection();if(!session)selectPanel(true);$('settings').close();if(session)note('Model selected. Review the destination before running.')}
  catch(e){configMessage(e.message)}
}
async function callAPI(target,messages,signal){
  const path=messages?'/chat/completions':'/models'
  const headers={}
  if(target.key)headers.Authorization='Bearer '+target.key
  if(bridge){headers['X-Quill-Bridge']=bridge;headers['X-Quill-Base']=target.base}
  const options={method:messages?'POST':'GET',headers,credentials:'omit',redirect:'error',referrerPolicy:'no-referrer',cache:'no-store',signal}
  if(messages){
    headers['Content-Type']='application/json'
    options.body=JSON.stringify({model:target.model,stream:false,messages})
  }
  let response
  try{response=await fetch((bridge?'/api':target.base)+path,options)}
  catch(e){
    if(signal.aborted)throw e
    throw Error('Connection failed. Verify the address and server, or use the Quill launcher if your browser blocks direct requests.')
  }
  if(!response.ok){
    const reasons={400:'Check model ID, request format and context length.',401:'Check the API key.',403:'Access denied. Check provider and permissions.',404:'Check API base URL and model ID.',413:'Request too large. Try Quick AI edit.',429:'Check quota or rate limits.',502:'Launcher could not reach the provider.',504:'The provider timed out. Try a shorter draft or faster model.'}
    throw Error('HTTP '+response.status+' · '+(reasons[response.status]||'Provider request failed.'))
  }
  let result
  try{result=await response.json()}catch{throw Error('Expected JSON. Check the API base URL.')}
  if(result?.error)throw Error('Provider returned an error. Check credentials, model and context size.')
  const output=result?.choices?.[0]?.message?.content
  if(messages&&(typeof output!=='string'||!output.trim()))throw Error('No text response. Choose a compatible chat model.')
  return result
}
async function probe(chat){
  if(probing)return
  const c=new AbortController()
  probing=c
  const timer=setTimeout(()=>c.abort(),180000)
  const controls=$('settings').querySelectorAll('input,select,button:not(#cancelConfig)')
  try{
    const target=readSettings(chat)
    controls.forEach(x=>x.disabled=true)
    configMessage(chat?'Testing model…':'Requesting model list…')
    const result=await callAPI(target,chat?[{role:'user',content:'Reply with OK.'}]:null,c.signal)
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
  }catch(e){configMessage(c.signal.aborted?'Test cancelled or timed out.':e.message)}
  finally{clearTimeout(timer);controls.forEach(x=>x.disabled=false);probing=null}
}
$('discover').onclick=()=>probe(false)
$('ping').onclick=()=>probe(true)
$('run').onclick=async()=>{
  if($('workflow').value==='full')return fullReview()
  if(!connection){openSettings();return}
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
  note('Running one request using short instructions. Close to stop.')
  try{
    const sample=picks.some(([k])=>['voice','style'].includes(k))?$('sample').value:''
    const messages=[{role:'system',content:boundary+'\n'+picks.map(x=>x[2]).join('\n')+'\nEditing level: '+$('mode').value+'. Return only the complete revised essay. No commentary or markdown fences.'},{role:'user',content:JSON.stringify({draft:s.original,sample})}]
    const result=await callAPI(target,messages,c.signal)
    if(session!==s||c.signal.aborted)return
    const choice=result.choices[0]
    if(choice.finish_reason==='length')throw Error('Output was cut short. Increase the output limit.')
    s.draft=choice.message.content.trim()
    s.notes.push({step:'Quick edit',note:'Used the selected summaries in one request.'})
    s.i=1
    $('work').hidden=false
    note('')
    render()
  }catch(e){if(session===s)note(e.message+' Close to retry. Your draft is unchanged.')}
  finally{if(controller===c)controller=null}
}
