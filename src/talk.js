const el=id=>document.getElementById(id)
let token='',epoch=0,stream,ctx,timer,finish,request,expiry
const mic=el('mic'),statusLine=el('status')
function release(){
 clearTimeout(timer)
 stream?.getTracks().forEach(t=>t.stop())
 stream=null;finish=null
}
function reset(){
 ++epoch;release();clearTimeout(expiry);request?.abort();ctx?.close();ctx=null;token=''
 mic.disabled=false;mic.textContent='شروع صحبت'
 el('hint').textContent='Quote filter';el('heard').textContent=el('reply').textContent=''
 statusLine.textContent='آمادهٔ شروع دوباره'
}
el('stop').onclick=reset
window.onpagehide=reset
document.onvisibilitychange=()=>{if(document.hidden)reset()}
function fail(e,id){
 if(epoch!==id)return
 reset()
 statusLine.textContent=e.name==='NotAllowedError'?'دسترسی میکروفون را بررسی کنید.':'آزمون متوقف شد. اتصال و مجوز صدا را بررسی کنید. '+e.message
}
async function send(samples,id){
 mic.disabled=true;statusLine.textContent='در حال پردازش روی کامپیوتر…'
 request=new AbortController()
 timer=setTimeout(()=>request.abort(),18000)
 const res=await fetch('/practice',{method:'POST',headers:{'Content-Type':'audio/wav','X-Practice':'1','X-Context':token},body:wav(samples),signal:request.signal})
 if(!res.ok)throw Error('HTTP '+res.status)
 const d=await res.json()
 if(id!==epoch)return
 clearTimeout(timer)
 token=d.context
 el('heard').textContent='Heard · '+(d.heard||'—')
 el('reply').textContent=d.prompt
 el('hint').textContent=({product:'Filter fifteen',quantity:'Fifteen each',readback:d.turn<4?'Change quantity to fifty each':'Yes',correct:'Change quantity to fifty each',retry:'Quote filter'})[d.phase]||''
 const player=ctx.createBufferSource()
 player.buffer=await ctx.decodeAudioData(Uint8Array.from(atob(d.sound),c=>c.charCodeAt(0)).buffer)
 if(id!==epoch)return
 player.connect(ctx.destination)
 statusLine.textContent='پاسخ دستیار'
 player.onended=()=>{
 if(id!==epoch)return
 ctx.close();ctx=null
 const done=['callback','review','cancelled'].includes(d.phase)||d.turn>=10
 if(done)token=''
 statusLine.textContent=done?'تمرین تمام شد. هیچ درخواستی ثبت نشد.':'برای نوبت بعد دکمه را بزنید.'
 mic.textContent=done?'تمرین تازه':'شروع صحبت';mic.disabled=false
 expiry=setTimeout(reset,150000)
 }
 player.start()
}
mic.onclick=async()=>{
 if(finish)return finish()
 const id=++epoch
 clearTimeout(expiry)
 mic.disabled=true
 try{
 ctx=new AudioContext({sampleRate:16000})
 await ctx.resume()
 if(id!==epoch)return
 await ctx.audioWorklet.addModule('/capture.js')
 if(id!==epoch)return
 const input=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true}})
 if(id!==epoch){input.getTracks().forEach(t=>t.stop());return}
 stream=input
 const source=ctx.createMediaStreamSource(stream),node=new AudioWorkletNode(ctx,'voice-capture')
 let samples=[],quiet=0,started=false
 finish=()=>{
 if(id!==epoch||!finish)return
 release();source.disconnect();node.disconnect()
 if(!started){reset();statusLine.textContent='صدایی تشخیص داده نشد.';return}
 send(samples.slice(0,128000),id).catch(e=>fail(e,id))
 }
 timer=setTimeout(finish,8000)
 node.port.onmessage=e=>{
 if(id!==epoch||!finish)return
 const x=e.data
 samples.push(...x)
 if(x.some(v=>Math.abs(v)>.035)){started=true;quiet=0}else quiet+=x.length
 if(samples.length>=128000||(started&&quiet>=9600))finish()
 }
 source.connect(node);node.connect(ctx.destination)
 mic.textContent='پایان صحبت';mic.disabled=false
 statusLine.textContent='در حال شنیدن…'
 }catch(e){fail(e,id)}
}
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

