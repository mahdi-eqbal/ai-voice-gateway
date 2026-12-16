const el=id=>document.getElementById(id)
let session
async function listInputs(){
 const select=el('inputs'),old=select.value
 try{
 const devices=await navigator.mediaDevices.enumerateDevices()
 const options=devices.filter(x=>x.kind==='audioinput'&&x.label&&x.deviceId).map(x=>new Option(x.label,x.deviceId))
 select.replaceChildren(new Option('Default',''),...options)
 if(options.some(o=>o.value===old))select.value=old
 }catch{}
}
listInputs()
function closeTest(){
 if(!session)return
 const {mic,ctx,timer}=session
 session=null
 clearTimeout(timer)
 mic?.getTracks().forEach(t=>t.stop())
 ctx?.close()
 el('start').disabled=el('check').disabled=el('inputs').disabled=false
}
el('stop').onclick=()=>{closeTest();el('result').textContent='متوقف شد'}
window.addEventListener('pagehide',closeTest)
document.addEventListener('visibilitychange',()=>{if(document.hidden)closeTest()})
el('start').onclick=()=>test(false)
el('check').onclick=()=>test(true)
async function test(only){
 if(session)return
 const current=session={}
 el('start').disabled=el('check').disabled=el('inputs').disabled=true
 const result=el('result')
 try{
 result.textContent='منتظر اجازهٔ میکروفون…'
 const ctx=current.ctx=new AudioContext()
 await ctx.resume()
 if(session!==current)return
 const mic=await navigator.mediaDevices.getUserMedia({audio:{...(el('inputs').value?{deviceId:{exact:el('inputs').value}}:{}),autoGainControl:false,noiseSuppression:false,echoCancellation:false}})
 if(session!==current){mic.getTracks().forEach(t=>t.stop());return}
 current.mic=mic
 const track=mic.getAudioTracks()[0]
 el('source').textContent='ورودی فعال • '+track.label
 listInputs()
 const samples=new Float32Array(2048)
 let maximum=0
 result.textContent=only?'اکنون دو بار نزدیک میکروفون دست بزنید.':'در حال آزمون، لطفاً سکوت کنید.'
 const meter=ctx.createAnalyser()
 meter.fftSize=2048;meter.smoothingTimeConstant=0
 ctx.createMediaStreamSource(mic).connect(meter)
 const freqs=[650,1100,850,1350],start=ctx.currentTime+.8
 const background=[],hits=[0,0,0,0]
 for(const [i,hz] of (only?[]:freqs).entries()){
 const oscillator=ctx.createOscillator(),gain=ctx.createGain(),t=start+i*.6
 oscillator.frequency.value=hz
 gain.gain.setValueAtTime(0,t);gain.gain.linearRampToValueAtTime(.08,t+.03)
 gain.gain.setValueAtTime(.08,t+.22);gain.gain.linearRampToValueAtTime(0,t+.25)
 oscillator.connect(gain);gain.connect(ctx.destination)
 oscillator.start(t);oscillator.stop(t+.26)
 }
 const bins=new Float32Array(meter.frequencyBinCount)
 function tick(){
 if(session!==current)return
 meter.getFloatTimeDomainData(samples)
 let rms=Math.sqrt(samples.reduce((sum,x)=>sum+x*x,0)/samples.length)
 maximum=Math.max(maximum,rms)
 const db=x=>Math.round(20*Math.log10(Math.max(1e-6,x)))
 el('level').value=Math.max(0,100+db(rms))
 el('peak').textContent='بیشینهٔ ورودی '+db(maximum)+' dBFS'
 meter.getFloatFrequencyData(bins)
 const elapsed=ctx.currentTime-start
 const levels=freqs.map(f=>{
 const j=Math.round(f*meter.fftSize/ctx.sampleRate)
 return Math.max(-110,...bins.slice(j-1,j+2))
 })
 if(elapsed<0)background.push(Math.max(...levels))
 const floor=Math.max(-90,...background)
 levels.forEach((v,i)=>{
 const offset=elapsed-.6*i
 if(offset>.04&&offset<.5&&v>floor+10&&v>Math.max(...levels.filter((_,k)=>k!==i))+8)hits[i]++
 })
 if(elapsed>(only?5.2:2.65)){
 const count=hits.filter(n=>n>=3).length
 if(only){
 result.textContent=track.muted?'مرورگر ورودی را موقتاً قطع کرده است.':maximum===0?'سکوت دیجیتال کامل. کلید قطع صدا، اتصال فیش و انتخاب ورودی را بررسی کنید.':maximum<.001?'سیگنال بسیار ضعیف است. اتصال و محل میکروفون را بررسی کنید.':'سیگنال دریافت شد. اگر نوار همزمان با دست زدن حرکت کرد، میکروفون پاسخ می‌دهد.'
 closeTest();return
 }
 result.textContent='پایان آزمون • '+count+' از ۴ بوق در میکروفون شناسایی شد. '+(count===4?'مسیر صوتی پاسخ داد.':'میزان صدا و انتخاب دستگاه را بررسی کنید.')
 closeTest()
 }else current.timer=setTimeout(tick,20)
 }
 tick()
 }catch(e){if(session===current){result.textContent=({NotAllowedError:'اجازهٔ میکروفون را در تنظیمات سایت مرورگر بررسی کنید.',NotFoundError:'ورودی صدا پیدا نشد.',NotReadableError:'ورودی باز نشد. برنامه‌های دیگر استفاده‌کننده از میکروفون را بررسی کنید.',OverconstrainedError:'دستگاه انتخاب‌شده در دسترس نیست.'}[e.name]||'آزمون اجرا نشد.')+' '+e.name;closeTest()}}
}
