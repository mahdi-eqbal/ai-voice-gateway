const el=id=>document.getElementById(id)
let current, ticket=crypto.randomUUID(), epoch=0, capture, busy=false
let live=false,remaining=0
function endCall(){
 live=false
 el('live').textContent='Guided call stopped. No further microphone capture.'
 el('auto').disabled=false
 el('guided').disabled=false
}
function interrupt(stop=true){
 if(stop&&live)endCall()
 epoch++
 const a=el('sound')
 a.onended=null
 a.pause()
 if(a.src) URL.revokeObjectURL(a.src)
 a.removeAttribute('src')
 if(capture) capture(false)
}
let session=new AbortController()
async function call(path,body){
 const signal=session.signal
 const h={'X-Lab-Key':el('key').value.trim()}
 if(path==='queue')h['X-Queue-View']='index'
 if(body) h['Content-Type']=body instanceof Blob?'audio/wav':'application/json'
 const r=await fetch('/v1/'+path,{signal,method:body?'POST':'GET',headers:h,body:body instanceof Blob?body:JSON.stringify(body)})
 if(!r.ok)throw Error('Request held ('+r.status+'). Check role, file or latest revision. Refresh before retry.')
 const result=await (r.headers.get('content-type').includes('json')?r.json():r.blob())
 signal.throwIfAborted()
 return result
}
function run(fn){return async()=>{
 el('error').textContent=''
 try{await fn()}catch(e){if(e.name==='AbortError')return;if(live)interrupt();el('error').textContent=e.message}
}}
function action(a,text,s,extra={}){
 return call('turn',{event:crypto.randomUUID(),ticket:s?.ticket||ticket,previous:s?.rev||0,action:a,text,binding:s?.binding||'',...extra})
}
const holdLabel={catalog_unverified:'Product unverified',quantity_unverified:'Quantity unverified'}
function describe(s){
 if(holdLabel[s.review_reason])return holdLabel[s.review_reason]+' · Routed to the desk. No item selected.'
 if(s.status==='cancelled')return 'Cancelled · No callback or order'
 if(s.status==='clarifying')return 'Revision '+s.rev+' · '+s.prompt
 const f=s.fields
 return 'Revision '+s.rev+' · '+s.status+' · '+(f?'RFQ '+f.sku+' × '+f.quantity+' each · Date unspecified':'Clarify product, quantity and unit with the desk')
}
async function turn(a,text='',blob){
 if(busy)return
 busy=true
 interrupt(false)
 const seq=epoch
 el('yes').disabled=true
 try{
 let extra={}
 el('heard').textContent=''
 if(!blob&&live)endCall()
 if(blob){
 el('text').value=''
 const d=await call(el('guided').checked?'audio?dialog=true':'audio',blob)
 if(epoch!==seq)return
 el('heard').textContent='Heard · '+(d.heard||'no clear speech')
 extra.media=d.media
 }
 const s=await action(a,text,current,extra)
 current=s
 el('cancelRequest').disabled=['cancelled','approved_fixture'].includes(s.status)
 if(s.prompt){
 const li=document.createElement('li')
 li.textContent=el('heard').textContent+' → '+s.prompt
 el('history').append(li)
 }
 el('result').textContent=describe(s)
 if(epoch!==seq)return
 el('yes').disabled=s.status!=='validated'
 const audio=await call('reply/'+ticket+'?rev='+s.rev)
 if(epoch===seq){
 el('sound').src=URL.createObjectURL(audio)
 if(live){
 el('sound').onended=()=>{
 if(!live||epoch!==seq)return
 if(['review','callback','cancelled'].includes(s.phase)||!remaining)return endCall()
 listenNext()
 }
 }
 await el('sound').play()
 }
 }finally{busy=false}
}
el('draft').onclick=run(()=>turn('draft',el('text').value))
el('human').onclick=run(()=>turn('human'))
el('cancelRequest').onclick=run(()=>{if(current&&confirm('Cancel this request and stop review?'))return turn('cancel')})
el('reset').addEventListener('click',()=>{if(!busy)el('cancelRequest').disabled=true})
el('yes').onclick=run(()=>turn('confirm','yes'))
el('stop').onclick=interrupt
el('reset').onclick=()=>{if(busy)return;interrupt();current=null;el('history').replaceChildren();ticket=crypto.randomUUID();el('yes').disabled=true;el('result').textContent='Ready';el('heard').textContent='';el('text').value=''}
el('file').onchange=run(()=>turn('draft','',el('file').files[0]))

function listenNext(){
 remaining--
 el('live').textContent='Listening for a synthetic voice turn. '+remaining+' more after this.'
 el('mic').click()
}
el('auto').onclick=()=>{
 if(live||busy||capture||!el('key').value.trim())return
 el('reset').click()
 live=true;remaining=8
 el('auto').disabled=true
 el('guided').checked=true
 el('guided').disabled=true
 listenNext()
}
el('mic').onclick=run(async()=>{
 if(capture)return capture(true)
 if(busy)return
 if(el('sound').paused)interrupt(false);else epoch++
 const seq=epoch
 const stream=await navigator.mediaDevices.getUserMedia({audio:{autoGainControl:false,noiseSuppression:false,echoCancellation:false}})
 if(seq!==epoch){stream.getTracks().forEach(t=>t.stop());return}
 let ctx
 let source,node
 try{
 ctx=new AudioContext({sampleRate:16000})
 await ctx.audioWorklet.addModule('/capture.js')
 if(epoch!==seq)throw Error('Cancelled')
 source=ctx.createMediaStreamSource(stream)
 node=new AudioWorkletNode(ctx,'voice-capture')
 }catch(e){stream.getTracks().forEach(t=>t.stop());ctx?.close();throw e}
 let data=[],quiet=0,started=false
 const cutoff=setTimeout(()=>{if(seq===epoch)interrupt()},14000)
 capture=send=>{
 if(!capture)return
 clearTimeout(cutoff)
 capture=null;stream.getTracks().forEach(t=>t.stop());node.disconnect();source.disconnect();ctx.close()
 el('mic').textContent='Start speaking'
 if(live&&!started){endCall();return}
 if(send)run(()=>turn('draft','',wav(data.slice(0,192000))))()
 }
 el('mic').textContent='Finish turn'
 node.port.onmessage=e=>{
 if(!capture||seq!==epoch)return
 const x=e.data
 data.push(...x)
 if(x.some(v=>Math.abs(v)>.04)){if(!started)el('sound').pause();started=true;quiet=0}else quiet+=x.length
 if((started&&quiet>=6400)||data.length>=192000)capture(true)
 }
 source.connect(node);node.connect(ctx.destination);await ctx.resume()
})
let queueItems=[]
let watchDesk=false,noticeVersion=0
function showDeadlines(data){
 watchDesk=true
 el('deadlines').hidden=false
 for(const [id,label] of [['late','overdue'],['soon','due within 15 min']]){
   el(id).textContent=data[id]+' '+label
   el(id).disabled=!data[id]
 }
 el('checked').textContent='Checked '+new Date(data.at).toLocaleTimeString()+' · Updates every minute while visible'
}
async function pollDesk(){
 if(!watchDesk||document.hidden)return
 const version=++noticeVersion
 try{
   const data=await call('deadlines')
   if(version===noticeVersion)showDeadlines(data)
 }catch{
   if(version!==noticeVersion)return
   el('checked').textContent='Deadlines unavailable. Refresh the queue.'
   for(const id of ['late','soon']){el(id).disabled=true;el(id).textContent='—'}
 }
}
setInterval(pollDesk,60000)
document.addEventListener('visibilitychange',pollDesk)
el('key').addEventListener('input',()=>{
 watchDesk=false
 noticeVersion++
 el('deadlines').hidden=true
 for(const id of ['late','soon','checked'])el(id).textContent=''
})
el('taskFilter').add(new Option('Due within 15 min','Soon'))
for(const [id,value] of [['late','Overdue'],['soon','Soon']]){
 el(id).onclick=run(async()=>{
   el('queueSearch').value=el('queueStatus').value=''
   el('unverified').checked=false
   el('taskFilter').value=value
   el('receiptFilter').value=''
   await refresh()
   el('queueCount').scrollIntoView({block:'center'})
 })
}
function exportSummary(data){
 const rows=[['snapshot_utc','group','metric','value']]
 const stamp=new Date(data.deadlines.at).toISOString()
 const add=(group,metric,n)=>{
   if(Number.isFinite(n)&&/^[a-z][a-z0-9_ ]*$/i.test(metric))rows.push([stamp,group,metric,n])
 }
 for(const name of ['statuses','tasks','desk_response','mailbox']){
   for(const [metric,n] of Object.entries(data[name]||{}))add(name,metric,n)
 }
 add('tasks','due_within_15_min',data.deadlines.soon)
 add('activity','updated_last_24h',data.recent)
 add('gateway','saved_receipts',data.receipts?.[0])
 add('gateway','unresolved_receipts',data.receipts?.[1])
 for(const t of data.teams)for(const field of ['open','late'])add('teams',t.team+'_'+field,t[field])
 for(const e of data.estimates)for(const field of ['cost','net','conservative'])add('illustrative_gbp',e.name+'_'+field,e[field])
 const url=URL.createObjectURL(new Blob([rows.map(row=>row.join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}))
 const a=document.createElement('a')
 a.href=url
 a.download='Fenmere-lab-'+stamp.slice(0,10)+'.csv'
 a.click()
 setTimeout(()=>URL.revokeObjectURL(url),1000)
}
function resetMetrics(){
 el('export').disabled=true
 el('export').onclick=null
 for(const id of ['totals','distribution','updated','mailbox','estimates'])el(id).replaceChildren()
}
el('key').addEventListener('input',resetMetrics)
el('metrics').onclick=run(async()=>{
 const key=el('key').value
 resetMetrics()
 const data=await call('dashboard')
 if(key!==el('key').value)return
 if(data.deadlines){
   noticeVersion++
   showDeadlines(data.deadlines)
   el('export').disabled=false
   el('export').onclick=()=>exportSummary(data)
 }
 const rows=Object.entries(data.statuses).sort((a,b)=>b[1]-a[1])
 const total=rows.reduce((n,row)=>n+row[1],0)
 const pending=['callback','audio_hold','clarifying','acknowledged'].reduce((n,k)=>n+(data.statuses[k]||0),0)
 const resp=data.desk_response
 const seconds=resp?.median_seconds
 for(const [label,value] of [['Enquiries',total],['Updated in 24h',data.recent],['Need attention',pending],
    ['Active invites',data.invites],['P02 receipts',data.receipts?.[0]??'—'],['Unresolved receipts',data.receipts?.[1]??'—'],
    ['Assigned',data.tasks?.assigned??'—'],['Open without team',data.tasks?.unassigned??'—'],['Past due',data.tasks?.overdue??'—'],
    ['Desk responses / referrals',resp?resp.answered+' / '+resp.referred:'—'],
    ['Median first desk response · answered only',seconds==null?'—':seconds<60?seconds.toFixed(1)+' s':Math.round(seconds/60)+' min']]){
   const card=document.createElement('div')
   const number=document.createElement('strong')
   number.textContent=value
   card.append(number,label)
   el('totals').append(card)
 }
 for(const [status,count] of rows){
   const row=document.createElement('label')
   const bar=document.createElement('progress')
   bar.max=total
   bar.value=count
   row.append(statusNames[status]||status.replaceAll('_',' '),bar,String(count))
   el('distribution').append(row)
 }
 for(const t of data.teams||[]){
   const line=document.createElement('p')
   line.textContent=t.team+' · '+t.open+' open · '+t.late+' overdue · Earliest deadline '+new Date(t.first_due).toLocaleString()
   el('distribution').append(line)
 }
 const m=data.mailbox
 el('mailbox').textContent=m?
   'Voicemail · '+(m.watching?'worker running':'worker offline')+' · '+m.ready+' waiting · '+m.processing+' processing · '+m.stalled+' stalled · '+m.overdue+' past due (included) · '+m.manual+' routed to manual review · '+m.delivered+' delivered':
   'Voicemail tracking unavailable'
 if(m&&Number.isInteger(m.desk_review)){
   const panel=document.createElement('div')
   for(const [filter,label,n] of [['all','Need review',m.desk_review],['free','No team',m.desk_unassigned],['late','Overdue',m.desk_overdue]]){
     const btn=document.createElement('button')
     btn.textContent=label+' · '+n
     btn.disabled=!n
     btn.onclick=run(async()=>{
       await refresh()
       if(key!==el('key').value||!panel.isConnected)return
       el('queueSearch').value=el('queueStatus').value=el('receiptFilter').value=''
       el('unverified').checked=false
       el('taskFilter').value='Mail:'+filter
       renderQueue()
       el('queueCount').scrollIntoView({block:'center'})
     })
     panel.append(btn)
   }
   el('mailbox').append(panel)
 }
 el('updated').textContent='Updated '+new Date().toLocaleString()+' · P02 counts reflect saved Gateway receipts.'
 if(data.estimates?.length){
   const gbp=new Intl.NumberFormat('en-GB',{style:'currency',currency:'GBP'})
   const title=document.createElement('h3')
   title.textContent='Monthly estimates · Illustrative only'
   const note=document.createElement('p')
   note.textContent='Net value assumes all saved staff time is usable. The cautious case uses half that time and one extra minute per call. Actual provider charges are not tracked here.'
   el('estimates').replaceChildren(title,note)
   for(const e of data.estimates){
     const row=document.createElement('p')
     const label=document.createElement('strong')
     label.textContent=e.name.toUpperCase()+' · '+e.calls+' calls · '+gbp.format(e.cost)+' estimated cost'
     row.append(label,document.createElement('br'),
       gbp.format(e.fixed)+' fixed + '+e.minutes+' min/call at '+gbp.format(e.rate)+'/min',
       document.createElement('br'),'Net value '+gbp.format(e.net)+' · Cautious '+gbp.format(e.conservative))
     el('estimates').append(row)
   }
 }
})
const statusNames={callback:'Needs human review',audio_hold:'Audio held for review',clarifying:'Clarification needed',validated:'Ready for caller confirmation',confirmed:'Caller confirmed',verified:'Desk verified',approved_fixture:'Fixture review complete',cancelled:'Cancelled'}
statusNames.acknowledged='Acknowledged · awaiting resolution'
el('queueStatus').add(new Option('Acknowledged','acknowledged'))
function correctionPanel(card,s){
 const existing=card.querySelector('.correction')
 if(existing){existing.querySelector('select').focus();return}
 const panel=document.createElement('div')
 panel.className='correction'
 const field=(label,node)=>{
   const wrap=document.createElement('label')
   wrap.append(label,node)
   panel.append(wrap)
   return node
 }
 const sku=field('Verified product',document.createElement('select'))
 sku.append(new Option('Choose a product',''))
 for(const code of ['F15','F50','V20'])sku.append(new Option(code,code))
 const qty=field('Units (1–99)',document.createElement('input'))
 qty.inputMode='numeric'
 qty.autocomplete='off'
 const preview=document.createElement('p')
 preview.setAttribute('role','status')
 const check=document.createElement('button'),save=document.createElement('button'),close=document.createElement('button')
 check.textContent='Preview line'
 save.textContent='Save for read-back'
 close.textContent='Discard changes'
 panel.append(preview,check,save,close)
 let revision=0,line=null
 function clear(){
   revision++
   line=null
   save.disabled=true
   check.disabled=false
   preview.textContent='Verify both fields with the caller. Saving requires a new confirmation.'
 }
 sku.onchange=qty.oninput=clear
 clear()
 close.onclick=()=>{clear();panel.remove()}
 check.onclick=async()=>{
   clear()
   const code=sku.value,n=qty.value.trim(),id=revision
   if(!code||!(/^[1-9][0-9]?$/.test(n))){
     preview.textContent='Choose a product and enter 1–99 whole units. No changes saved.'
     return
   }
   check.disabled=true
   preview.textContent='Checking sample catalogue…'
   try{
     const item=await call('search_product?sku='+encodeURIComponent(code))
     if(!panel.isConnected||revision!==id)return
     if(item.sku!==code||item.unit!=='each'||item.catalog!==1||!item.name)throw Error()
     line='quote '+code+' '+n+' each'
     preview.textContent=code+' × '+n+' each · '+item.name+' · Sample catalogue v1 · Checked '+new Date().toLocaleString()+' · Stock and price unavailable. Awaiting caller confirmation after saving.'
     save.disabled=false
   }catch{
     if(revision===id)preview.textContent='Catalogue check unavailable. No changes saved.'
   }finally{if(revision===id)check.disabled=false}
 }
 save.onclick=async()=>{
   if(!line||save.disabled||!panel.isConnected)return
   const command=line
   line=null
   for(const node of [sku,qty,save,check,close])node.disabled=true
   try{
     await action('edit',command,s)
     preview.textContent='Saved for read-back. Refreshing the queue…'
     await refresh()
   }catch{
     preview.textContent='Refresh the queue and check the latest revision before retrying.'
     close.disabled=false
   }
 }
 card.append(panel)
 sku.focus()
}
function renderQueue(page=0){
 if(!Number.isInteger(page))page=0
 const count=status=>queueItems.filter(item=>item.status===status).length
 el('summary').replaceChildren()
 for(const [status,label] of [['','All enquiries'],['callback','Callbacks'],['audio_hold','Audio holds'],['confirmed','Awaiting verification'],['verified','Ready for review'],['approved_fixture','Reviews complete']]){
   const metric=document.createElement('button')
   const total=document.createElement('strong')
   total.textContent=status?count(status):queueItems.length
   metric.append(total,label)
   metric.setAttribute('aria-pressed',String(el('queueStatus').value===status))
   metric.onclick=()=>{
     el('queueStatus').value=status
     el('queueSearch').value=''
     el('unverified').checked=false
     el('taskFilter').value=''
     el('receiptFilter').value=''
     renderQueue()
   }
   el('summary').append(metric)
 }
 const query=el('queueSearch').value.trim().toLowerCase()
 const status=el('queueStatus').value
 const taskFilter=el('taskFilter').value
 const receiptFilter=el('receiptFilter').value
 const filtered=queueItems.filter(s=>{
   if(receiptFilter&&s.handoff?.state!==receiptFilter)return false
   const f=s.followup
   if(/^lab-00[123]$/.test(query)&&s.account?.toLowerCase()!==query)return false
   if(taskFilter.startsWith('Mail:')){
     if(!s.voicemail?.review)return false
     if(taskFilter==='Mail:late'&&!s.voicemail.overdue)return false
     if(taskFilter==='Mail:free'&&!s.voicemail.unassigned)return false
   }else if(taskFilter&&(!f||!(taskFilter==='Overdue'?f.overdue:taskFilter==='Soon'?f.soon:taskFilter===(f.team||'Unassigned'))))return false
   return (!el('unverified').checked||holdLabel[s.review_reason])&&(!status||s.status===status)&&(!query||[s.ticket,s.ticket.replaceAll('-',''),s.status,s.source,s.fields?.sku,s.fields?.quantity,f?.team,f?.task,s.account,s.handoff?.case].some(x=>String(x??'').toLowerCase().includes(query)))
 })
 el('queue').replaceChildren()
 el('queueCount').textContent=queueItems.length?filtered.length+' of '+queueItems.length+' requests match. '+queueItems.filter(s=>['callback','audio_hold','clarifying','acknowledged'].includes(s.status)).length+' need review.':'No requests in the lab queue.'
 const size=25,start=page*size
 const pages=el('queuePages')
 pages.replaceChildren()
 if(filtered.length>size){
   const nav=(label,target,disabled)=>{
     const button=document.createElement('button')
     button.textContent=label
     button.disabled=disabled
     button.onclick=()=>renderQueue(target)
     return button
   }
   pages.append(nav('Previous',page-1,page===0),
     ' '+(start+1)+'–'+Math.min(start+size,filtered.length)+' of '+filtered.length+' ',
     nav('Next',page+1,start+size>=filtered.length))
 }
 for(const s of filtered.slice(start,start+size)){
 const card=document.createElement('section')
 const title=document.createElement('h3')
 title.textContent=(statusNames[s.status]||s.status)+' · '+(s.fields?s.fields.sku+' × '+s.fields.quantity+' '+s.fields.unit:'No verified product line')
 const ticket=document.createElement('p')
 ticket.textContent='Tracking code '+s.ticket
 const source=document.createElement('p')
 source.textContent='Request '+(s.source||'No transcript or text supplied')+' · '+(s.owner==='desk'?'Operator review':'No assigned review')
 card.append(title,ticket,source)
 if(s.phone){
   const label=document.createElement('p')
   label.textContent='Simulated phone · '+s.phone.outcome.replaceAll('_',' ')+' → '+s.phone.route+' · No outbound call'
   card.append(label)
 }
 if(s.voicemail){
   const m=s.voicemail
   const note=document.createElement('p')
   note.className='mailReview'
   note.textContent='Voicemail'+(m.manual?' · Manual intake':'')+(m.review?
     ' · '+(s.followup?.team||'No team assigned')+' · '+(m.overdue?'Overdue':'Due')+
     (m.due?' '+new Date(m.due).toLocaleString():' date unavailable'):'')
   card.append(note)
 }
 if(holdLabel[s.review_reason]){
   source.textContent=holdLabel[s.review_reason]+' · Ask for the exact catalogue code and quantity before editing. No product selected.'
 }
 if(s.sample_replay)title.prepend('Recorded sample · ')
 function button(title,fn){
 const b=document.createElement('button');b.textContent=title;b.onclick=run(fn);card.append(b)
 }
 const log=document.createElement('ol')
 card.append(log)
 if('followup' in s){
   if(s.account)button('Related requests · '+s.account,()=>{
     el('queueSearch').value=s.account
     el('queueStatus').value=el('taskFilter').value=''
     el('receiptFilter').value=''
     el('unverified').checked=false
     renderQueue()
   })
   const f=s.followup
   const box=document.createElement('details')
   box.className='tasks'
   const head=document.createElement('summary')
   head.textContent=!f?'Follow-up history · Closed':!f.team?'Assign follow-up':(f.overdue?'Overdue · ':'')+f.team+' · '+f.task+' · '+new Date(f.due).toLocaleString()
   if(f?.overdue)head.className='late'
   box.append(head)
   if(f){
     const select=(label,values,value)=>{
       const field=document.createElement('label'),menu=document.createElement('select')
       for(const item of values)menu.add(new Option(item,item))
       if(value)menu.value=value
       field.append(label,menu);box.append(field)
       return menu
     }
     const team=select('Team',['Sales','Technical','Service'],f.team)
     const task=select('Next action',['Review request','Check product','Clarify quantity','Check callback'],f.task)
     const due=select('Due in minutes',[15,60,240,1440],60)
     const account=select('Synthetic account',['Unlinked','LAB-001','LAB-002','LAB-003'],s.account)
     const save=document.createElement('button')
     save.textContent='Save follow-up'
     save.onclick=run(async()=>{
       save.disabled=true
       try{
         await call('tasks/'+s.ticket,{rev:s.rev,version:f.version||0,team:team.value,task:task.value,minutes:Number(due.value),account:account.value==='Unlinked'?null:account.value})
         await refresh()
       }finally{save.disabled=false}
     })
     box.append(save)
   }
   const history=document.createElement('ol')
   box.append(history)
   box.ontoggle=run(async()=>{
     if(!box.open)return
     const rows=await call('tasks/'+s.ticket)
     history.replaceChildren()
     for(const row of rows){
       const li=document.createElement('li')
       li.textContent=new Date(row.created).toLocaleString()+' · Rev '+row.rev+' · '+row.team+' · '+(row.account||'Unlinked')+' · '+row.task+' · Due '+new Date(row.due).toLocaleString()
       history.append(li)
     }
   })
   card.append(box)
 }
 if(s.fields?.sku){
   const product=document.createElement('p')
   product.setAttribute('role','status')
   button('Check product',async()=>{
     product.textContent='Checking local catalogue…'
     try{
       const item=await call('search_product?sku='+encodeURIComponent(s.fields.sku))
       if(item.sku!==s.fields.sku||item.unit!==s.fields.unit||item.catalog!==s.fields.catalog)throw Error()
       product.textContent=item.sku+' · '+item.name+' · '+item.unit+' · Sample catalogue v'+item.catalog+
         ' · Checked '+new Date().toLocaleString()+' · Stock and price unavailable.'
     }catch{
       product.textContent='Catalogue match unavailable. Ask the desk to verify the product. Stock and price unknown.'
     }
   })
   card.append(product)
 }
 if(s.handoff){
   const badge=document.createElement('p')
   badge.className='caseState '+s.handoff.state
   badge.textContent=s.handoff.state==='received'?'Gateway receipt · P02 sandbox case '+s.handoff.case+' · Review only':
     s.handoff.state==='local'?'Gateway only · No saved P02 receipt':'Receipt mismatch or missing reply · Do not resend'
   card.insertBefore(badge,source)
 }
 if(s.status==='approved_fixture'){
   const receipt=document.createElement('p')
   receipt.setAttribute('role','status')
   button('Check P02 receipt',async()=>{
     receipt.textContent='Checking saved receipt…'
     try{
       const result=await call('review-receipt/'+s.ticket)
       receipt.textContent=result.state==='received'
         ? 'P02 sandbox · Saved case '+result.case
         : result.state==='local'?'Gateway review only · No P02 receipt':'Reconciliation required. Do not resend.'
       if(s.handoff&&(s.handoff.state!==result.state||s.handoff.case!==result.case))await refresh()
     }catch(error){
       receipt.textContent='Receipt unavailable. Check desk access.'
       throw error
     }
   })
   card.append(receipt)
 }
 button('Turn history',async()=>{
 const rows=await call('history/'+s.ticket)
 log.replaceChildren()
 for(const row of rows){
 const li=document.createElement('li')
 li.textContent=[row.rev,row.created&&new Date(row.created).toLocaleString(),row.actor,row.action,row.heard,row.source,row.prompt,holdLabel[row.review_reason]].filter(Boolean).join(' · ')
 if(row.media&&row.action==='draft'){
 const replay=document.createElement('button')
 replay.textContent='Play turn '+row.rev
 replay.onclick=run(async()=>{
 interrupt()
 const seq=epoch
 const sound=await call('replay/'+row.media)
 if(seq!==epoch)return
 el('sound').src=URL.createObjectURL(sound)
 await el('sound').play()
 })
 li.append(replay)
 }
 log.append(li)
 }
 })
 if(s.media)button('Replay',async()=>{interrupt();el('sound').src=URL.createObjectURL(await call('replay/'+s.media));await el('sound').play()})
 for(const [state,a,t] of [['callback','ack',''],['confirmed','verify','fixture contact checked'],['verified','approve','review only']]){
 if(s.status===state)button(a+' (fixture)',async()=>{await action(a,t,s);await refresh()})
 }
 if('followup' in s&&!['approved_fixture','cancelled'].includes(s.status))button('Correct',()=>correctionPanel(card,s))
 el('queue').append(card)
 }
}
async function refresh(){
 const key=el('key').value
 const items=await call('queue')
 if(key!==el('key').value)return
 queueItems=items
 const taskSelect=el('taskFilter')
 const desk=items.some(s=>'followup' in s)
 if(desk&&!taskSelect.querySelector('optgroup')){
   const group=document.createElement('optgroup')
   group.label='Voicemail review'
   for(const [id,label] of [['all','Voicemail · Needs review'],['free','Voicemail · No team'],['late','Voicemail · Overdue']])
     group.append(new Option(label,'Mail:'+id))
   taskSelect.append(group)
 }
 if(items.some(s=>'followup' in s)){watchDesk=true;pollDesk()}
 renderQueue()
}
el('queueSearch').addEventListener('input',renderQueue)
el('queueStatus').addEventListener('change',renderQueue)
el('unverified').addEventListener('change',renderQueue)
el('taskFilter').addEventListener('change',renderQueue)
el('receiptFilter').addEventListener('change',renderQueue)
el('refresh').onclick=run(refresh)
let invitation=null
function clearGuestLink(){
 el('portalLink').hidden=true
 el('portalLink').removeAttribute('href')
 invitation=null
 el('revoke').hidden=true
 el('inviteStatus').textContent=''
 el('guestLink').hidden=true
 el('guestLink').removeAttribute('href')
}
el('key').addEventListener('input',()=>{
 clearGuestLink()
 el('inviteRows').replaceChildren()
 el('access').open=false
 el('summary').textContent=''
})
el('invite').onclick=run(async()=>{
 const key=el('key').value
 const invite=await call('invite',{})
 if(key!==el('key').value)return
 el('guestLink').href=invite.link
 el('portalLink').href='http://127.0.0.1:8772/fenmere/'+new URL(invite.link,location.origin).hash
 el('portalLink').hidden=false
 invitation=invite.invitation
 el('revoke').hidden=!invitation
 el('guestLink').hidden=false
 if(el('access').open)await listInvites()
})
async function revoke(id){
 if(!id||!confirm('End access for this link? Existing requests stay in the queue.'))return
 await call('invite/'+id+'/revoke',{})
 if(id===invitation)clearGuestLink()
 el('inviteStatus').textContent='Guest access ended. Request history retained.'
 await listInvites()
}
async function listInvites(){
 const rows=await call('invitations')
 const target=el('inviteRows')
 target.replaceChildren()
 if(!rows.length)target.textContent='No active invitations.'
 for(const row of rows){
   const p=document.createElement('p'),stop=document.createElement('button')
   stop.textContent='End access'
   stop.onclick=run(()=>revoke(row.invitation))
   p.append(row.reference+' · Expires '+new Date(row.expires).toLocaleTimeString()+' ',stop)
   target.append(p)
 }
}
el('revoke').onclick=run(()=>revoke(invitation))
el('listInvites').onclick=run(listInvites)
el('access').ontoggle=run(async()=>{if(el('access').open)await listInvites()})
el('sync').onclick=run(async()=>{
 if(busy)return
 interrupt()
 current=await call('status/'+ticket)
 el('cancelRequest').disabled=['cancelled','approved_fixture'].includes(current.status)
 el('result').textContent=describe(current)
 el('text').value=current.source||''
 el('yes').disabled=current.status!=='validated'
})

document.addEventListener('visibilitychange',()=>{if(document.hidden&&(live||capture))interrupt()})
el('key').addEventListener('input',()=>{
 session.abort()
 session=new AbortController()
 interrupt()
 queueItems=[]
 el('taskFilter').querySelector('optgroup')?.remove()
 current=null
 ticket=crypto.randomUUID()
 for(const id of ['queue','queuePages','summary','history','heard','result','error'])el(id).replaceChildren()
 for(const id of ['file','text','queueSearch','queueStatus','taskFilter','receiptFilter'])el(id).value=''
 el('unverified').checked=false
 el('yes').disabled=el('cancelRequest').disabled=true
 el('queueCount').textContent='Queue not loaded.'
})
window.addEventListener('pagehide',interrupt)




