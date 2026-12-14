// Only the user-chosen profile label is visible outside the encrypted payload.
const storagePrefix='quill.connection.v1:'
const encoder=new TextEncoder()
const profileKey=name=>storagePrefix+name
async function deriveKey(pass,salt){
  if(!crypto.subtle)throw Error('Use the local launcher for encrypted profiles.')
  const source=await crypto.subtle.importKey('raw',encoder.encode(pass),'PBKDF2',false,['deriveKey'])
  return crypto.subtle.deriveKey({name:'PBKDF2',salt,iterations:600000,hash:'SHA-256'},source,
    {name:'AES-GCM',length:256},false,['encrypt','decrypt'])
}
function profiles(selected=''){
  const list=$('profiles')
  list.replaceChildren(new Option('Choose a saved connection',''))
  try{
    for(const k of Object.keys(localStorage).filter(k=>k.startsWith(storagePrefix)).sort()){
      const name=k.slice(storagePrefix.length)
      list.add(new Option(name,name))
    }
  }catch{configMessage('Browser storage unavailable. You can still connect for this session.')}
  list.value=selected
  $('profileName').value=selected
  $('savedList').hidden=$('savedActions').hidden=list.options.length<=1
  $('vault').open=list.options.length>1
  $('vaultTitle').textContent=list.options.length>1?'Saved connections':'Save a connection'
}
$('profiles').onchange=()=>{
  $('profileName').value=$('profiles').value
  $('pass').value=''
  configMessage('')
}
async function profileAction(action){
  const name=action==='save'?$('profileName').value.trim():$('profiles').value
  const pass=$('pass').value
  const id=profileKey(name)
  const controls=$('settings').querySelectorAll('button,input,select')
  try{
    if(!name)throw Error(action==='save'?'Give this connection a name.':'Choose a saved connection.')
    if(action==='remove'){
      if(!confirm('Delete the saved connection “'+name+'” from this browser?'))return
      localStorage.removeItem(id)
      profiles()
      $('pass').value=''
      configMessage('Saved copy removed. Disconnect to clear an active model.')
      return
    }
    if(!pass)throw Error('Enter the profile passphrase.')
    if(!crypto.subtle)throw Error('Use the local launcher for encrypted storage.')
    controls.forEach(x=>x.disabled=true)
    const aad=encoder.encode(id)
    if(action==='save'){
      const target=readSettings()
      if(pass.length<10)throw Error('Choose a passphrase with at least 10 characters.')
      if(target.key===pass||(target.key&&name.includes(target.key))||name.includes(pass))throw Error('Use a different name and passphrase from the API key.')
      if(localStorage.getItem(id)&&!confirm('Replace saved connection “'+name+'”?'))return
      const salt=crypto.getRandomValues(new Uint8Array(16)),iv=crypto.getRandomValues(new Uint8Array(12))
      const key=await deriveKey(pass,salt)
      const data=await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:aad},key,encoder.encode(JSON.stringify(target)))
      if(!$('settings').open)return
      localStorage.setItem(id,JSON.stringify({salt:[...salt],iv:[...iv],data:[...new Uint8Array(data)]}))
      profiles(name)
      configMessage('Encrypted profile saved. Choose '+$('useConfig').textContent+' to connect.')
    }else{
      let target
      try{
        const {salt,iv,data}=JSON.parse(localStorage.getItem(id))
        const key=await deriveKey(pass,new Uint8Array(salt))
        const decrypted=await crypto.subtle.decrypt({name:'AES-GCM',iv:new Uint8Array(iv),additionalData:aad},key,new Uint8Array(data))
        target=JSON.parse(new TextDecoder().decode(decrypted))
      }catch{throw Error('Could not unlock. Check the passphrase or saved profile.')}
      if(!$('settings').open)return
      $('provider').value=target.provider
      $('provider').onchange()
      $('base').value=target.base
      updateKeyHint()
      $('model').value=target.model
      $('token').value=target.key
      readSettings()
      configMessage('Unlocked. Check the destination, then choose '+$('useConfig').textContent+'.')
    }
    $('pass').value=''
  }catch(e){
    configMessage(e instanceof DOMException?'Storage unavailable. Check browser privacy settings and free space.':e.message)
  }finally{controls.forEach(x=>x.disabled=false)}
}
$('saveProfile').onclick=()=>profileAction('save')
$('unlock').onclick=()=>profileAction('unlock')
$('removeProfile').onclick=()=>profileAction('remove')
