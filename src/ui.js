const el=id=>document.getElementById(id)
let current, ticket=crypto.randomUUID(), epoch=0, capture, busy=false
function interrupt(){
 epoch++
 const a=el('sound')
 a.pause()
 if(a.src) URL.revokeObjectURL(a.src)
 a.removeAttribute('src')
 if(capture) capture(false)
}
async function call(path,body){
 const h={'X-Lab-Key':el('key').value.trim()}
 if(body) h['Content-Type']=body instanceof Blob?'audio/wav':'application/json'
 const r=await fetch('/v1/'+path,{method:body?'POST':'GET',headers:h,body:body instanceof Blob?body:JSON.stringify(body)})
 if(!r.ok)throw Error('Request held ('+r.status+'). Check role, file or latest revision. Refresh before retry.')
 return r.headers.get('content-type').includes('json')?r.json():r.blob()
}
function run(fn){return async()=>{
 el('error').textContent=''
 try{await fn()}catch(e){el('error').textContent=e.message}
}}
function action(a,text,s,extra={}){
 return call('turn',{event:crypto.randomUUID(),ticket:s?.ticket||ticket,previous:s?.rev||0,action:a,text,binding:s?.binding||'',...extra})
}
function describe(s){
 const f=s.fields
 return 'Revision '+s.rev+' · '+s.status+' · '+(f?'RFQ '+f.sku+' × '+f.quantity+' each · Date unspecified':'Clarify product, quantity and unit with the desk')
}
async function turn(a,text='',blob){
 if(busy)return
 busy=true
 interrupt()
 const seq=epoch
 el('yes').disabled=true
 try{
 let extra={}
 el('heard').textContent=''
 if(blob){
 el('text').value=''
 const d=await call('audio',blob)
 if(epoch!==seq)return
 el('heard').textContent='Heard · '+(d.heard||'no clear speech')
 extra.media=d.media
 }
 const s=await action(a,text,current,extra)
 current=s
 el('result').textContent=describe(s)
 if(epoch!==seq)return
 el('yes').disabled=s.status!=='validated'
 const audio=await call('reply/'+ticket+'?rev='+s.rev)
 if(epoch===seq){
 el('sound').src=URL.createObjectURL(audio)
 await el('sound').play()
 }
 }finally{busy=false}
}
el('draft').onclick=run(()=>turn('draft',el('text').value))
el('human').onclick=run(()=>turn('human'))
el('yes').onclick=run(()=>turn('confirm','yes'))
el('stop').onclick=interrupt
el('reset').onclick=()=>{if(busy)return;interrupt();current=null;ticket=crypto.randomUUID();el('yes').disabled=true;el('result').textContent='Ready';el('heard').textContent='';el('text').value=''}
el('file').onchange=run(()=>turn('draft','',el('file').files[0]))
function wav(samples){
 // Align the leading quiet region for the grammar decoder. Keep 100ms before threshold.
 const onset=samples.findIndex(v=>Math.abs(v)>100/32768)
 if(onset>4000)samples=samples.slice(onset-4000)
 const buf=new ArrayBuffer(44+2*samples.length),v=new DataView(buf)
 for(const [p,str] of [[0,'RIFF'],[8,'WAVEfmt '],[36,'data']])for(let i=0;i<str.length;i++)v.setUint8(p+i,str.charCodeAt(i))
 for(const [p,x] of [[4,buf.byteLength-8],[16,16],[24,16000],[28,32000],[40,buf.byteLength-44]])v.setUint32(p,x,true)
 for(const [p,x] of [[20,1],[22,1],[32,2],[34,16]])v.setUint16(p,x,true)
 samples.forEach((s,i)=>v.setInt16(44+2*i,Math.max(-1,Math.min(1,s))*32767,true))
 return new Blob([buf],{type:'audio/wav'})
}
el('mic').onclick=run(async()=>{
 if(capture)return capture(true)
 if(busy)return
 if(el('sound').paused)interrupt();else epoch++
 const seq=epoch
 const stream=await navigator.mediaDevices.getUserMedia({audio:{autoGainControl:false,noiseSuppression:false,echoCancellation:false}})
 if(seq!==epoch){stream.getTracks().forEach(t=>t.stop());return}
 const ctx=new AudioContext({sampleRate:16000})
 let source,node
 try{
 await ctx.audioWorklet.addModule('/capture.js')
 if(epoch!==seq)throw Error('Cancelled')
 source=ctx.createMediaStreamSource(stream)
 node=new AudioWorkletNode(ctx,'voice-capture')
 }catch(e){stream.getTracks().forEach(t=>t.stop());ctx.close();throw e}
 let data=[],quiet=0,started=false
 capture=send=>{
 if(!capture)return
 capture=null;stream.getTracks().forEach(t=>t.stop());node.disconnect();source.disconnect();ctx.close()
 el('mic').textContent='Start speaking'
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
async function refresh(){
 const list=await call('queue')
 el('queue').replaceChildren()
 for(const s of list){
 const card=document.createElement('section')
 card.textContent=describe(s)+' · '+s.ticket+' · Source: '+s.source+' '
 function button(title,fn){
 const b=document.createElement('button');b.textContent=title;b.onclick=run(fn);card.append(b)
 }
 if(s.media)button('Replay',async()=>{interrupt();el('sound').src=URL.createObjectURL(await call('replay/'+s.media));await el('sound').play()})
 for(const [state,a,t] of [['callback','ack',''],['confirmed','verify','fixture contact checked'],['verified','approve','review only']]){
 if(s.status===state)button(a+' (fixture)',async()=>{await action(a,t,s);await refresh()})
 }
 if(s.status!=='approved_fixture')button('Correct',async()=>{const t=prompt('Correct full RFQ',s.source);if(t){await action('edit',t,s);await refresh()}})
 el('queue').append(card)
 }
}
el('refresh').onclick=run(refresh)
el('sync').onclick=run(async()=>{
 if(busy)return
 interrupt()
 current=await call('status/'+ticket)
 el('result').textContent=describe(current)
 el('text').value=current.source||''
 el('yes').disabled=current.status!=='validated'
})

el('key').addEventListener('input',()=>{el('queue').replaceChildren();interrupt()})
window.addEventListener('pagehide',interrupt)


