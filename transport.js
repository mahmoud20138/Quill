// Parse the public content channel of OpenAI-compatible Server-Sent Events.
// Never apply a partial response after a disconnect or an invalid event.
function errorDetail(payload,key){
  const message=typeof payload?.error==='string'?payload.error:payload?.error?.message
  return typeof message==='string'?' Provider message · '+mask(message,key).trim().slice(0,400):''
}
async function streamResult(response,item,key,signal){
  const reader=response.body.getReader(),decoder=new TextDecoder()
  let buffer='',output='',usage,finish=null,done=false,received=0,lastPaint=0
  const paint=()=>{
    item.output=mask(output,key,!done&&!finish)
    lastPaint=performance.now()
    updateActivity()
  }
  function event(block){
    const data=block.split(/\r?\n/).filter(line=>line.startsWith('data:')).map(line=>line.slice(5).trimStart()).join('\n')
    if(!data)return
    if(data.trim()==='[DONE]'){done=true;return}
    let chunk
    try{chunk=JSON.parse(data)}catch{throw Error('Invalid streaming response. Try disabling Stream replies.')}
    if(chunk?.error)throw Error('Provider returned a streaming error.'+errorDetail(chunk,key))
    if(chunk?.usage)item.usage=usage=visibleUsage(chunk.usage)
    const choice=chunk?.choices?.find?.(c=>(c.index??0)===0)
    if(choice?.finish_reason)finish=choice.finish_reason
    const text=choice?.delta?.content
    if(typeof text!=='string'||!text)return
    if(!output){
      item.first=performance.now()-item.started
      item.phase='Receiving'
      listActivity()
    }
    output+=text
    if(!item.output||performance.now()-lastPaint>100)paint()
  }
  try{
    while(!done){
      const part=await reader.read()
      signal.throwIfAborted()
      received+=part.value?.length||0
      if(received>8*1024*1024)throw Error('The stream exceeded the 8 MB limit.')
      buffer+=decoder.decode(part.value,{stream:!part.done})
      const blocks=buffer.split(/\r?\n\r?\n/)
      buffer=blocks.pop()
      for(const block of blocks){event(block);if(done)break}
      if(part.done){if(!done&&buffer)event(buffer);break}
    }
    if(!done&&!finish)throw Error('Stream interrupted. Partial output was not applied.')
    return {choices:[{message:{role:'assistant',content:output},finish_reason:finish}],usage}
  }finally{
    paint()
    reader.cancel().catch(()=>{})
  }
}
async function callAPI(target,messages,job,title,pause=true){
  const signal=job.signal
  const path=messages?'/chat/completions':'/models'
  const body=messages?{model:target.model,stream:$('streamReplies').checked,messages}:null
  const item=startRecord(target,body,job,title)
  job.traceId=item.id
  try{
    if(messages&&(pause==='always'||(pause&&$('pauseReview').checked)))await approveRequest(item,signal)
    signal.throwIfAborted()
    item.started=performance.now()
    item.phase='Waiting'
    if(chosen===item&&$('activity').open)chooseItem(item,'reply')
    else listActivity()
    const headers={}
    if(target.key)headers.Authorization='Bearer '+target.key
    if(bridge){headers['X-Quill-Bridge']=bridge;headers['X-Quill-Base']=target.base}
    const options={method:body?'POST':'GET',headers,credentials:'omit',redirect:'error',referrerPolicy:'no-referrer',cache:'no-store',signal}
    if(body){
      body.stream=item.stream
      headers['Content-Type']='application/json'
      if(body.stream)headers.Accept='text/event-stream'
      options.body=JSON.stringify(body)
    }
    let response
    try{response=await fetch((bridge?'/api':target.base)+path,options)}
    catch{throw Error('Connection failed. Check the server and address or try the Quill launcher.')}
    item.http=response.status
    if(!response.ok){
      const reasons={400:'Check model ID, request format and context length.',401:'Check the API key.',403:'Access denied. Check provider and permissions.',404:'Check API base URL and model ID.',413:'Request too large. Turn off full guides or shorten the draft.',429:'Check quota or rate limits.',502:'Launcher could not reach the provider.',504:'The provider timed out. Try a shorter draft or faster model.'}
      let detail=''
      if(response.headers.get('Content-Type')?.includes('json')){
        try{detail=errorDetail(await response.json(),target.key)}catch{ /* Status is sufficient for malformed errors. */ }
      }
      throw Error('HTTP '+response.status+' · '+(reasons[response.status]||'Provider request failed.')+(response.status===400&&body?.stream?' Try disabling Stream replies.':'')+detail)
    }
    let result
    if(body&&response.headers.get('Content-Type')?.toLowerCase().includes('text/event-stream')){
      result=await streamResult(response,item,target.key,signal)
    }else{
      try{result=await response.json()}catch{throw Error('Expected JSON. Check the API base URL.')}
    }
    signal.throwIfAborted()
    if(result?.error)throw Error('Provider returned an error. Check credentials, model and context size.'+errorDetail(result,target.key))
    if(body){
      const choice=result?.choices?.[0],text=choice?.message?.content
      if(typeof text!=='string'||!text.trim())throw Error('No text response. Choose a compatible chat model.')
      item.output=mask(text,target.key)
      item.usage=visibleUsage(result.usage)
      item.finish=typeof choice.finish_reason==='string'?mask(choice.finish_reason,target.key).slice(0,60):undefined
      if(item.finish==='length')throw Error('Output was cut short. Increase the context or output limit and retry.')
      if(item.finish&&item.finish!=='stop')throw Error('The model did not finish normally. Review the response.')
    }else{
      if(!Array.isArray(result?.data))throw Error('Unexpected model list. Enter the model ID manually.')
      const ids=result.data.map(x=>x?.id).filter(x=>typeof x==='string'&&x)
      if(!ids.length)throw Error('No models listed. Enter the model ID manually.')
      item.output=mask(ids.join('\n'),target.key)
    }
    finishRecord(item,'done','Complete')
    return result
  }catch(e){
    const stopped=signal.aborted
    const reason=stopped?(item.started==null?'Cancelled before sending.':'Stopped. The provider may still bill this request.'):
      (e instanceof TypeError?'Response interrupted. Check the connection.':mask(e.message,target.key))
    finishRecord(item,stopped?'cancelled':'error',stopped?'Cancelled':'Failed',reason)
    throw Error(reason)
  }
}
