// Word-level comparisons stay in the current tab. Keep exact text offsets for undo.
const splitText=t=>t.match(/[\p{L}\p{M}\p{N}]+(?:['’][\p{L}\p{M}\p{N}]+)*|\s+|[^\s]/gu)||[]
const words=t=>t.match(/[\p{L}\p{M}\p{N}]+(?:['’][\p{L}\p{M}\p{N}]+)*/gu)?.length||0
function changesBetween(a,b){
  if(a===b)return {parts:[{same:a}],coarse:false}
  const raw=Diff.diffArrays(splitText(a),splitText(b),{maxEditLength:1200,timeout:140})
  if(!raw)return {parts:[{old:a,new:b,offset:0}],coarse:true}
  const parts=[]
  let offset=0,run=null
  for(const [i,item] of raw.entries()){
    const text=item.value.join('')
    const gap=run && !item.added && !item.removed && /^[ \t]+$/.test(text) && i+1<raw.length
    if(!item.added&&!item.removed&&!gap){
      parts.push({same:text})
      run=null
    }else{
      if(!run){run={old:'',new:'',offset};parts.push(run)}
      if(!item.added)run.old+=text
      if(!item.removed)run.new+=text
    }
    if(!item.removed)offset+=text.length
  }
  return {parts,coarse:false}
}
function markText(parent,tag,text){
  if(!text)return
  const el=document.createElement(tag)
  el.textContent=text
  if(!text.trim()){
    el.className='spaceEdit'
    el.title='Whitespace change'
    el.dataset.symbol=text.includes('\n')?'↵':'␣'
  }
  parent.append(el)
}
let pendingDiff
function showComparison(){
  clearTimeout(pendingDiff)
  if(!session||$('finished').hidden)return
  const a=session.original,b=$('after').value
  $('diffContent').hidden=a===b
  $('finished').classList.toggle('same',a===b)
  if(a===b&&session.manual)$('editRevision').open=true
  const {parts,coarse}=changesBetween(a,b)
  const edits=parts.filter(p=>p.same===undefined)
  const oldWords=words(a),newWords=words(b)
  const added=edits.reduce((n,e)=>n+words(e.new),0)
  $('wordShare').hidden=coarse||!newWords||!edits.length
  $('wordShare').textContent=(newWords?Math.round(100*added/newWords):0)+'% of revised words are new'
  refreshScan()
  $('oldCount').textContent=oldWords+' words'
  $('newCount').textContent=newWords+' words'
  $('differenceCount').textContent=coarse?'Large rewrite · comparing whole drafts':
    edits.length?edits.length+(edits.length===1?' change':' changes'):'No differences'
  $('addedCount').textContent='+ '+edits.reduce((n,e)=>n+words(e.new),0)+' words added'
  $('removedCount').textContent='− '+edits.reduce((n,e)=>n+words(e.old),0)+' words removed'
  for(const id of ['before','revised','inlineDiff','editList'])$(id).replaceChildren()
  if(!edits.length)$('editList').textContent='Both drafts are identical.'
  let index=0
  for(const p of parts){
    if(p.same!==undefined){
      for(const id of ['before','revised','inlineDiff'])$(id).append(p.same)
      continue
    }
    markText($('before'),'del',p.old)
    markText($('revised'),'ins',p.new)
    markText($('inlineDiff'),'del',p.old)
    markText($('inlineDiff'),'ins',p.new)
    const row=document.createElement('div'),line=document.createElement('div'),btn=document.createElement('button')
    row.className='editRow'
    line.dir='auto'
    markText(line,'del',p.old)
    if(p.new&&p.old)line.append(' → ')
    markText(line,'ins',p.new)
    btn.textContent=coarse?'Restore original':'Revert'
    btn.setAttribute('aria-label','Revert change '+(++index))
    btn.onclick=()=>{
      if($('after').value!==b){showComparison();return}
      $('after').value=b.slice(0,p.offset)+p.old+b.slice(p.offset+p.new.length)
      reviewWarning()
      showComparison()
    }
    row.append(line,btn)
    $('editList').append(row)
  }
}
function setView(view){
  for(const btn of document.querySelectorAll('[data-view]')){
    const active=btn.dataset.view===view
    btn.setAttribute('aria-pressed',String(active))
    $(btn.dataset.view).hidden=!active
  }
}
for(const btn of document.querySelectorAll('[data-view]'))btn.onclick=()=>setView(btn.dataset.view)
$('after').oninput=()=>{
  refreshScan()
  reviewWarning()
  clearTimeout(pendingDiff)
  pendingDiff=setTimeout(showComparison,140)
}
$('compare').onclick=()=>{
  if(!valid())return
  session={original:baseline??d.value,draft:d.value,notes:[],list:[],i:0,manual:true}
  $('imports').replaceChildren()
  $('inventory').replaceChildren()
  $('overview').textContent='Edit the new version or paste a second draft below. Comparison runs on this device.'
  $('work').hidden=false
  note('')
  render()
  $('review').showModal()
  $('review').scrollTop=0
}

$('resetBase').onclick=()=>{
  session.original=d.value
  $('resetBase').hidden=true
  reviewWarning()
  showComparison()
}
