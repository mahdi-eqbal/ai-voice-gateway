const el=id=>document.getElementById(id)
el('leave').onclick=()=>{
 if(!confirm('Leave this tab? Your invitation stays valid until expiry. This does not cancel an enquiry.'))return
 sessionStorage.removeItem('fenmere.guest')
 stopSample()
 location.replace(location.pathname)
}
function progress(step){
 const steps=el('journey')
 steps.hidden=!step
 el('leave').hidden=!step
 Array.from(steps.children).forEach((li,i)=>{
   if(i+1===step)li.setAttribute('aria-current','step')
   else li.removeAttribute('aria-current')
 })
}
window.addEventListener('hashchange',()=>{if(location.hash)location.reload()})
const token=location.hash.slice(1)||sessionStorage.getItem('fenmere.guest')
if(location.hash){
 sessionStorage.setItem('fenmere.guest',token)
 history.replaceState(null,'',location.pathname)
}
function show(step,title,detail,line='',reference=''){
 for(const [id,value] of Object.entries({step,title,detail,line,reference}))el(id).textContent=value
 el('actions').replaceChildren()
}
function button(label,handler){
 const b=document.createElement('button')
 b.textContent=label
 b.onclick=handler
 el('actions').append(b)
}
const samples=[
 [0,'Quote filter.','Which filter do you need?','Choose a model'],
 [1,'Filter fifteen.','How many units do you need?','F15'],
 [2,'Fifteen each.','Fifteen units of filter fifteen. Is that correct?','F15 × 15 each'],
 [3,'Change quantity to fifty each.','Fifty units of filter fifteen. Is that correct?','F15 × 50 each'],
 [5,'Yes.','Ready for desk review.','F15 × 50 each']
]
const playback=new Audio()
let speech
function stopSample(){
 playback.pause()
 playback.onended=null
 playback.onerror=null
 if(speech)window.speechSynthesis.cancel()
 speech=null
}
window.addEventListener('pagehide',stopSample)
function playSample(index){
 stopSample()
 const [clip,caller,reply,line]=samples[index]
 show('Synthetic audio · '+(index+1)+' of 5',reply,'Caller: '+caller,line)
 playback.src='./guest/sample/'+clip
 playback.onended=()=>{
   const voice=window.speechSynthesis?.getVoices().find(v=>v.localService&&v.lang.startsWith('en'))
   if(!voice)return
   speech=new SpeechSynthesisUtterance(reply)
   speech.voice=voice
   window.speechSynthesis.speak(speech)
 }
 playback.onerror=()=>el('error').textContent='Audio unavailable. Follow the sample in text.'
 playback.play().catch(error=>{
   if(error.name!=='AbortError')el('error').textContent='Audio unavailable. Follow the sample in text.'
 })
 if(index+1<samples.length)button('Next turn',()=>playSample(index+1))
 else button('Review before sending',()=>preview(true))
 button('Replay',()=>playSample(index))
 button('Exit sample',()=>preview())
}
function customise(selected=''){
 if(typeof selected!=='string')selected=''
 show('Sample catalogue','Choose a product and quantity','Select 1–99 individual units.','')
 const sku=document.createElement('select')
 for(const [code,label] of [['F15','Filter 15'],['F50','Filter 50'],['V20','Valve 20']]){
   sku.add(new Option(label,code))
 }
 const qty=document.createElement('input')
 if(selected)sku.value=selected
 Object.assign(qty,{type:'number',min:'1',max:'99',step:'1',value:'15',required:true})
 const form=document.createElement('form')
 if(selected)qty.value=''
 for(const [label,control] of [['Product',sku],['Quantity',qty]]){
   const field=document.createElement('label')
   field.append(label,control)
   form.append(field)
 }
 function update(){
   el('line').textContent=qty.validity.valid?sku.value+' × '+qty.valueAsNumber+' each':'Enter a whole quantity'
 }
 form.oninput=update
 update()
 const submit=document.createElement('button')
 submit.textContent='Send for read-back'
 form.append(submit)
 form.onsubmit=event=>{
   event.preventDefault()
   request('submit',0,{sku:sku.value,quantity:qty.valueAsNumber})
 }
 el('actions').append(form)
 button('Back',()=>preview())
}
function preview(corrected=false){
 stopSample()
 el('error').textContent=''
 show('Sample enquiry',corrected?'Review the revised quantity':'You asked for 15 filters',
      corrected?'Send the revised line to the demo desk, then confirm the read-back.':'Change the quantity while keeping the same filter model.',
      corrected?'F15 × 50 each':'F15 × 15 each')
 if(!corrected)button('Start live voice demo',startVoice)
 if(corrected)button('Send for read-back',()=>request('submit',0,{sku:'F15',quantity:50}))
 else button('Change to 50 units',()=>preview(true))
 button('Choose another line',customise)
 button('Ask an operator',()=>request('callback',0))
 button('Cancel',()=>{
   show('Cancelled','Enquiry discarded','Nothing was sent to the desk.')
   button('Start again',()=>preview())
 })
 if(!corrected){
   const group=document.createElement('div')
   group.className='voice-options'
   const heading=document.createElement('h3')
   heading.textContent='Try a voice enquiry'
   group.append(heading)
   for(const [name,description,handler] of [
     ['Play sample call','Listen first. Nothing goes to the desk.',()=>playSample(0)],
     ['Replay verified sample to desk','Follow five recorded turns using saved recognition results.',()=>request('rehearse',0)],
     ['Analyse synthetic call','Process each sample with local speech recognition for desk review.',()=>request('listen',0)],
     ['Send sample voicemail','Send a recorded message for the operator to check.',()=>request('message',0)]
   ]){
     const option=document.createElement('button')
     option.textContent=name
     option.onclick=handler
     const hint=document.createElement('small')
     hint.textContent=description
     group.append(option,hint)
   }
   el('actions').append(group)
 }
}
const messages={
 audio_hold:'Your voice message is waiting for a desk review. Refresh after the operator checks the details.',
 validated:'Please check the product and quantity before confirming.',
 confirmed:'Confirmed. Waiting for the demo verifier.',
 verified:'Verified. Waiting for desk review.',
 approved_fixture:'Demo review complete. No order has been placed.',
 callback:'Your request for assistance is in the desk queue.',
 acknowledged:'The desk has acknowledged your request.',
 cancelled:'This enquiry was cancelled.'
}
async function request(action,revision,fields={}){
 if(!token){
   progress(0)
   return show('Private preview','An invitation is required','Open the link from the demo desk on this computer. No sign-up or payment is needed.')
 }
 el('error').textContent=''
 for(const b of el('actions').querySelectorAll('button'))b.disabled=true
 try{
   const response=await fetch('./guest/request',{
     method:action?'POST':'GET',
     headers:{'X-Demo-Token':token||'','Content-Type':'application/json'},
     body:action?JSON.stringify({action,revision,...fields}):undefined
   })
   if(response.status===403){
     progress(0)
     sessionStorage.removeItem('fenmere.guest')
     return show('Access unavailable','Ask the desk for a new invitation','Demo links expire after 30 minutes.')
   }
   if(!response.ok)throw Error()
   const s=await response.json()
   progress(s.status==='new'?1:s.status==='validated'?2:3)
   if(s.status==='cancelled')el('journey').hidden=true
   const mode=s.sample_replay?'rehearse':'listen'
   if(s.status==='new')return preview()
   const next=s.voice&&s.revision<samples.length&&['product','quantity','readback'].includes(s.phase)
   const detail=s.status==='callback'&&s.sku&&!s.voice
     ? 'Your spoken details are in the queue for operator review. No order has been placed.'
     : s.voice&&s.status==='callback'
     ? 'Speech needs manual review. The desk can replay the audio and correct the line.'
     : s.prompt||messages[s.status]||'Desk review in progress.'
   const label=s.voice&&mode==='rehearse'?'Recorded sample · ':''
   show(label+'Revision '+s.revision,'Enquiry status',detail,
        s.sku?s.sku+' × '+s.quantity+' each':s.status==='cancelled'?'No further review':next?'Collecting details':'Operator assistance','Reference '+s.reference)
   if(next)button(mode==='rehearse'?'Replay next turn':'Analyse next turn',()=>request(mode,s.revision))
   if(s.status==='validated')button('Confirm this line',()=>request('confirm',s.revision))
   if(!['approved_fixture','cancelled'].includes(s.status))button('Cancel enquiry',()=>{
     if(confirm('Cancel this enquiry and stop review?'))request('cancel',s.revision)
   })
   button('Refresh status',()=>request())
 }catch{
   show('Update unavailable','Check the latest status','The desk may have updated your request.')
   button('Refresh status',()=>request())
 }
}
request()
