const el=id=>document.getElementById(id)
let current=null
function guide(step,say,hint){
 el('step').textContent=step
 el('say').textContent=say
 el('hint').textContent=hint
}
function freeGuide(){
 guide('یک کالا، از ۱ تا ۹۹ عدد','Filter 15 · Filter 50 · Valve 20','مدل و تعداد را به انگلیسی بگویید. اگر هر دو درست تکرار شد تأیید کنید و خلاصه را ببینید.')
}
el('freeTalk').onchange=()=>{
 el('script').hidden=el('freeTalk').checked
 el('guide').hidden=false
 if(el('freeTalk').checked)freeGuide()
 else guide('تمرین راهنما','I need fifteen units of filter fifteen.','ابتدا ۱۵ عدد فیلتر ۱۵ بخواهید.')
}
function coach(s,role,text){
 if(s.freeTalk)return
 const t=text.toLowerCase().replace(/\bfifteen\b/g,'15').replace(/\bfifty\b/g,'50').replace(/[.,?!]/g,' ').replace(/\s+/g,' ').trim()
 if(role==='user'){
 if(/\b50 units?\b|quantity to 50\b/.test(t))s.changed=true
 if(s.matched&&/^(yes|yes correct|yes that['’]s correct|yes that is correct|correct)$/.test(t)){
 s.confirmed=true
 el('preview').textContent='✓ تأیید شنیده شد • دیدن خلاصه'
 guide('تأیید شنیده شد','', 'بعد از پاسخ دستیار، «پایان تماس و دیدن خلاصه» را بزنید.')
 }else{
 el('preview').textContent='پایان تماس و دیدن خلاصه'
 s.matched=false
 s.confirmed=false
 guide('گوش دهید','','منتظر بازخوانی مدل و تعداد بمانید.')
 }
 return
 }
 if(s.confirmed)return
 if(!s.started)return
 if(s.changed&&/^(you want |you need |so )?50 units of filter 15 is that (correct|right)$/.test(t)){
 s.matched=true
 guide('۳ از ۳ • فقط اگر ۵۰ عدد فیلتر ۱۵ شنیدید','Yes, that’s correct.','اگر اشتباه بود تأیید نکنید. مدل و تعداد را دوباره بگویید.')
 }else if(!s.changed&&/\b15 units of filter 15\b/.test(t)){
 guide('۲ از ۳ • تعداد را اصلاح کنید','Actually, make it fifty units.','مدل همان فیلتر ۱۵ می‌ماند.')
 }else{
 s.matched=false
 guide('در صورت ابهام درخواست را کامل بگویید',s.changed?'I need fifty units of filter fifteen.':'I need fifteen units of filter fifteen.','تا بازخوانی درست، تأیید نکنید.')
 }
}
function controls(){ el('setup').hidden=!!current?.live;
 el('freeTalk').disabled=!!current
 el('live').disabled=!!current||!el('consent').checked
 el('echo').disabled=el('consent').disabled=!!current
 el('stop').disabled=!current&&!el('log').childElementCount
}
el('consent').onchange=controls
function finish(s,message,reason){
 if(s!==current)return
 current=null
 el('guide').hidden=true
 el('preview').hidden=el('summary').hidden=true
 el('line').textContent=''
 if(s){
 clearTimeout(s.offer)
 clearTimeout(s.timer)
 s.stream?.getTracks().forEach(t=>t.stop())
 if(reason&&s.live&&s.ws?.readyState===WebSocket.OPEN)s.ws.send(reason)
 s.ws?.close()
 s.ctx?.close()
 }
 el('status').textContent=message
 el('level').value=0
 el('consent').checked=false
 controls()
}
el('stop').onclick=()=>{el('log').replaceChildren();finish(current,'متوقف شد. دکمهٔ قطع زده شد.','stop')}
document.onvisibilitychange=()=>{
 if(document.hidden&&current){
 el('log').replaceChildren()
 finish(current,'صفحه از دید خارج شد و میکروفون خاموش شد.','hidden')
 }
}
async function begin(mode){
 if(current||(mode==='live'&&!el('consent').checked))return
 const s=current={},echo=mode==='echo'
 s.live=!echo
 s.freeTalk=el('freeTalk').checked
 el('stop').textContent=echo?'قطع آزمون':'لغو بدون ارسال'
 el('preview').textContent='پایان تماس و دیدن خلاصه'
 el('guide').hidden=echo
 if(!echo&&s.freeTalk)freeGuide()
 else if(!echo)guide('۱ از ۳ • بعد از خوشامدگویی بگویید','I need fifteen units of filter fifteen.','ابتدا ۱۵ عدد فیلتر ۱۵ بخواهید.')
 controls()
 el('log').replaceChildren()
 el('status').textContent='در انتظار مجوز میکروفون…'
 try{
 const ctx=s.ctx=new AudioContext({sampleRate:16000})
 await ctx.resume()
 await ctx.audioWorklet.addModule('/capture.js')
 if(s!==current)return
 const stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true,channelCount:1}})
 if(s!==current){stream.getTracks().forEach(t=>t.stop());return}
 s.stream=stream
 if(ctx.sampleRate!==16000)throw Error()
 const node=new AudioWorkletNode(ctx,'voice-capture')
 const ws=s.ws=new WebSocket('ws://'+location.host+'/'+mode)
 ws.binaryType='arraybuffer'
 let ready=false,played=false,next=0,n=0,buf=new Int16Array(echo?80000:320),playing=new Set()
 el('status').textContent='در حال اتصال…'
 s.timer=setTimeout(()=>finish(s,'زمان آزمون تمام شد.','timeout'),echo?16000:76000)
 ws.onclose=e=>{if(!played)finish(s,s.sent?'رسید مشخص نیست. دوباره ارسال نکنید.':s.preview?'پیش‌نمایش پایان یافت. ارسالی انجام نشد.':!ready?'اتصال برقرار نشد.':e.wasClean?'تماس پایان یافت. درخواستی ثبت نشد.':'ارتباط قطع شد. درخواستی ثبت نشد.')}
 el('preview').onclick=()=>preview(false)
 function preview(auto){
 if(current!==s||!ready||echo||s.preview)return
 s.preview=true;el('script').open=false
 el('guide').hidden=true
 ready=false
 el('preview').hidden=true
 stream.getTracks().forEach(t=>t.stop())
 playing.forEach(x=>x.stop())
 el('level').value=0
 clearTimeout(s.timer)
 s.timer=setTimeout(()=>finish(s,s.sent?'رسید نامشخص است. دوباره ارسال نکنید.':'زمان بررسی تمام شد.'),60000)
 el('status').textContent='میکروفون خاموش شد. در حال بررسی…'
 ws.send(auto?'ready-preview':'preview')
 }
 ws.onmessage=({data})=>{
 if(current!==s)return
 if(data==='offer-preview'&&!s.preview){
 clearTimeout(s.offer)
 s.offer=setTimeout(()=>preview(false),1800)
 return
 }
 if(data==='multiple')return finish(s,'چند کالا مطرح شد. این تمرین فقط یک قلم را می‌پذیرد. هیچ قلمی ارسال نشد.')
 if(data==='ambiguous')return finish(s,'مشخص نشد مدل تغییر کرد یا تعداد. چیزی ارسال نشد.')
 if(data==='cancelled')return finish(s,'درخواست را لغو کردید. چیزی ارسال نشد.')
 if(data==='handoff')return finish(s,'درخواست اپراتور شنیده شد. انتقال زنده در این تمرین فعال نیست. چیزی ارسال نشد.')
 if(data==='unverified')return finish(s,'مدل، تعداد و تأیید نهایی با هم تطبیق نداشتند. چیزی ارسال نشد.')
 if(data==='uncertain')return finish(s,'رسید مشخص نیست. دوباره ارسال نکنید.')
 if(data==='auto-preview')return preview(true)
 if(typeof data==='string'&&/^queued:[a-f0-9]{10}$/.test(data)&&s.sent){
 el('stop').textContent='پاک کردن متن'
 return finish(s,'به صف بررسی آزمایشی رسید. کد پیگیری \u2066'+data.slice(7)+'\u2069 • سفارشی ثبت نشد.')
 }
 if(s.preview){
 if(typeof data==='string'&&data.startsWith('{')){
 const m=JSON.parse(data)
 if(!m.preview)return
 el('status').textContent='خلاصه را بررسی کنید.'
 el('line').textContent=m.preview.sku+' × '+m.preview.quantity+' each'
 el('summary').hidden=false
 el('summary').scrollIntoView({block:'center'})
 el('review').disabled=false
 el('review').onclick=()=>{
 if(current!==s||s.sent)return
 s.sent=true
 el('stop').disabled=true
 el('review').disabled=true
 el('status').textContent='در انتظار رسید…'
 ws.send('review:'+m.nonce)
 }
 }
 return
 }
 if(data==='limit')return finish(s,'زمان ۵۵ ثانیه‌ای تمرین تمام شد.')
 if(data==='ready'){
 ready=true
 el('preview').hidden=echo
 el('status').textContent=echo?'الان پنج ثانیه صحبت کنید.':'متصل شدید. به انگلیسی صحبت کنید.'
 ctx.createMediaStreamSource(stream).connect(node)
 node.connect(ctx.destination)
 }else if(data instanceof ArrayBuffer){
 const pcm=new Int16Array(data),audio=ctx.createBuffer(1,pcm.length,16000)
 audio.copyToChannel(Float32Array.from(pcm,x=>x/32768),0)
 const source=ctx.createBufferSource()
 source.buffer=audio;source.connect(ctx.destination)
 next=Math.max(next,ctx.currentTime+.02)
 playing.add(source)
 source.onended=()=>{playing.delete(source);if(echo)finish(s,'آزمون محلی تمام شد.')}
 source.start(next);next+=audio.duration
 if(echo)played=true
 }else if(data==='interrupt'){
 clearTimeout(s.offer)
 playing.forEach(x=>x.stop());next=0
 }else if(data.startsWith('{')){
 const m=JSON.parse(data),log=el('log'),last=log.lastElementChild
 if(m.role==='user')clearTimeout(s.offer)
 if(last?.dataset.role===m.role)last.append(' '+m.text)
 else{
 const p=document.createElement('p')
 p.dataset.role=m.role
 p.textContent=(m.role==='user'?'You: ':'AI: ')+m.text
 log.append(p)
 }
 log.scrollTop=log.scrollHeight
 if(m.role==='user')s.started=true
 coach(s,m.role,log.lastElementChild.textContent.replace(/^(You|AI): /,''))
 }else finish(s,data==='locked'?'تماس روی کامپیوتر فعال نشده است.':'ارتباط در دسترس نیست.')
 }
 node.port.onmessage=({data})=>{
 if(!ready||current!==s||ws.readyState!==1)return
 if(ws.bufferedAmount>32000)return finish(s,'ارتباط کند است. تماس قطع شد.','slow')
 if(echo)el('status').textContent='الان صحبت کنید • '+Math.ceil((80000-n)/16000)+' ثانیه باقی مانده'
 let peak=0
 for(const x of data){
 peak=Math.max(peak,Math.abs(x))
 buf[n++]=Math.max(-32768,Math.min(32767,Math.round(x*32767)))
 if(n===buf.length){
 ws.send(buf);n=0
 if(echo){ready=false;stream.getTracks().forEach(t=>t.stop());el('status').textContent='بازپخش محلی…';return}
 }
 }
 el('level').value=Math.min(1,peak*4)
 }
 }catch(e){finish(s,'میکروفون یا پردازش صوت آماده نیست. مجوز Chrome را بررسی کنید.')}
}
el('live').onclick=()=>begin('live')
el('echo').onclick=()=>begin('echo')


