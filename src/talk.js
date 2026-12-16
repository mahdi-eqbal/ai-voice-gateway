const el=id=>document.getElementById(id)
let token='',epoch=0,stream,ctx,timer,finish,request,expiry
const mic=el('mic'),statusLine=el('status')
const synth=window.speechSynthesis,voices=el('voices'),info=el('voiceInfo')
let speaking=null,watchdog,chosen=false
function refreshVoices(){
 const before=voices.value
 const local=(synth?.getVoices()||[]).filter(v=>v.localService===true&&/^en([-_]|$)/i.test(v.lang))
 local.sort((a,b)=>Number(/^en-GB/i.test(b.lang))-Number(/^en-GB/i.test(a.lang)))
 voices.replaceChildren(new Option('eSpeak NG · PC',''))
 for(const v of local){
 const opt=new Option(v.name+' · '+v.lang,v.voiceURI||v.name)
 opt.localVoice=v
 voices.add(opt)
 }
 if(!chosen&&local.length)voices.selectedIndex=1
 else voices.value=before
 if(voices.selectedIndex<0)voices.selectedIndex=0
 updateVoice()
}
function updateVoice(){
 const selected=voices.selectedOptions[0]?.localVoice
 el('preview').disabled=!selected
 info.textContent=selected?'صدای محلی گوشی انتخاب شد. برای نمونه نیازی به میکروفون نیست.':voices.length>1?'صدای قبلی کامپیوتر انتخاب شد.':'مرورگر صدای انگلیسی محلی معرفی نکرد. صدای کامپیوتر فعال است.'
}
voices.onchange=()=>{chosen=true;updateVoice()}
synth?.addEventListener('voiceschanged',refreshVoices)
refreshVoices()
function stopVoice(){
 clearTimeout(watchdog)
 if(speaking){speaking=null;synth.cancel()}
}
function localSpeak(text,complete,fallback){
 const v=voices.selectedOptions[0]?.localVoice
 if(!v?.localService||!window.SpeechSynthesisUtterance)return fallback()
 const u=new SpeechSynthesisUtterance(text)
 speaking=u;u.voice=v;u.lang=v.lang;u.rate=.94
 const settle=ok=>{
 if(speaking!==u)return
 speaking=null;clearTimeout(watchdog)
 if(ok)complete()
 else {synth.cancel();info.textContent='صدای گوشی پخش نشد. برای پاسخ از صدای کامپیوتر استفاده می‌شود.';fallback()}
 }
 u.onend=()=>settle(true)
 u.onerror=()=>settle(false)
 watchdog=setTimeout(()=>settle(false),15000)
 try{synth.speak(u)}catch{settle(false)}
}
el('preview').onclick=()=>{
 if(mic.disabled||finish||stream||speaking)return
 mic.disabled=true
 const ready=()=>{mic.disabled=false}
 localSpeak('Which product? Filter fifteen, filter fifty, or valve twenty?',ready,ready)
}
function release(){
 clearTimeout(timer)
 stream?.getTracks().forEach(t=>t.stop())
 stream=null;finish=null
}
function reset(){
 ++epoch;stopVoice();release();clearTimeout(expiry);request?.abort();ctx?.close();ctx=null;token=''
 mic.disabled=false;mic.textContent='شروع صحبت'
 el('hint').textContent='Quote filter';el('heard').textContent=el('reply').textContent=''
 el('why').textContent=el('summary').textContent=''
 el('manual').hidden=true
 statusLine.textContent='آمادهٔ شروع دوباره'
}
el('stop').onclick=reset
el('manual').onclick=()=>{
 reset()
 statusLine.textContent='تمرین دستی پایان یافت. تأیید صوتی انجام نشد و درخواستی ثبت نشد.'
}
el('example').onclick=async()=>{
 reset()
 const id=epoch
 mic.disabled=true
 try{
 const res=await fetch('/practice/example',{method:'POST',headers:{'X-Practice':'1'}})
 if(!res.ok)throw Error('HTTP '+res.status)
 const data=await res.json()
 if(id!==epoch)return
 token=data.context
 el('summary').textContent='F15 × 50 each'
 el('hint').textContent='Yes, correct'
 statusLine.textContent='مثال آماده است. شروع صحبت را بزنید و پس از پیام شنیدن، عبارت را یک‌سره بگویید.'
 mic.disabled=false
 expiry=setTimeout(reset,150000)
 }catch(e){fail(e,id)}
}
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
 el('summary').textContent=d.slots?d.slots.sku+' × '+d.slots.quantity+' each':''
 el('manual').hidden=!d.retry
 const reasons={weak:'سطح صوت پایین بود.',unmatched:'موتور پاسخ کوتاه هیچ عبارتی پیدا نکرد.',other:'موتور پاسخ کوتاه عبارت دیگری برداشت کرد.',disagree:'دو روش تشخیص روی پاسخ توافق نداشتند.',similarity:'صدا به نمونه‌های مصنوعی تأیید شباهت کافی نداشت.',ambiguous:'امتیاز دو پاسخ نزدیک بود.',conflict:'نتیجه با تشخیص مکالمه سازگار نبود.'}
 el('why').textContent=d.retry?((reasons[d.reason]||'تأیید رد شد.')+' طول ورودی '+(samples.length/16000).toFixed(1)+' ثانیه'):''
 
 el('heard').textContent=d.heard?'Heard · '+d.heard:(d.retry?'تأیید واضح نبود. تعداد قبلی حفظ شد.':'صدا رسید، اما عبارت شناسایی نشد.')
 el('reply').textContent=d.prompt
 el('hint').textContent=d.retry?'Yes, correct':({product:'Filter fifteen',quantity:'Fifteen each',readback:d.turn<4?'Change quantity to fifty each':'Yes, correct',correct:'Change quantity to fifty each',retry:'Quote filter'})[d.phase]||''
 const player=ctx.createBufferSource()
 player.buffer=await ctx.decodeAudioData(Uint8Array.from(atob(d.sound),c=>c.charCodeAt(0)).buffer)
 if(id!==epoch)return
 player.connect(ctx.destination)
 statusLine.textContent='پاسخ دستیار'
 const complete=()=>{
 if(id!==epoch)return
 ctx.close();ctx=null
 const done=['callback','review','cancelled'].includes(d.phase)||d.turn>=10
 if(done)token=''
 statusLine.textContent=done?'تمرین تمام شد. هیچ درخواستی ثبت نشد.':'برای نوبت بعد دکمه را بزنید.'
 mic.textContent=done?'تمرین تازه':'شروع صحبت';mic.disabled=false
 expiry=setTimeout(reset,150000)
 }
 player.onended=complete
 localSpeak(d.prompt,complete,()=>{if(id===epoch)player.start()})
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
 if(!started||samples.length<3200){
 ctx.close();ctx=null;mic.disabled=false;mic.textContent='شروع صحبت'
 statusLine.textContent=started?'عبارت خیلی کوتاه بود. دوباره بگویید.':'صدا به آستانهٔ شروع نرسید. نزدیک‌تر صحبت کنید.'
 expiry=setTimeout(reset,150000);return
 }
 send(samples.slice(0,128000),id).catch(e=>fail(e,id))
 }
 timer=setTimeout(finish,8000)
 node.port.onmessage=e=>{
 if(id!==epoch||!finish)return
 const x=e.data
 samples.push(...x)
 if(x.some(v=>Math.abs(v)>.035)){started=true;quiet=0}else quiet+=x.length
 if(samples.length>=128000||(started&&quiet>=14400))finish()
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

