const el=id=>document.getElementById(id)
let session
function closeTest(){
 if(!session)return
 const {mic,ctx,timer}=session
 session=null
 clearTimeout(timer)
 mic?.getTracks().forEach(t=>t.stop())
 ctx?.close()
 el('start').disabled=false
}
el('stop').onclick=()=>{closeTest();el('result').textContent='متوقف شد'}
window.addEventListener('pagehide',closeTest)
document.addEventListener('visibilitychange',()=>{if(document.hidden)closeTest()})
el('start').onclick=async()=>{
 if(session)return
 const current=session={}
 el('start').disabled=true
 const result=el('result')
 try{
 result.textContent='منتظر اجازهٔ میکروفون…'
 const ctx=current.ctx=new AudioContext()
 await ctx.resume()
 if(session!==current)return
 const mic=await navigator.mediaDevices.getUserMedia({audio:{autoGainControl:false,noiseSuppression:false,echoCancellation:false}})
 if(session!==current){mic.getTracks().forEach(t=>t.stop());return}
 current.mic=mic
 result.textContent='در حال آزمون، لطفاً سکوت کنید.'
 const meter=ctx.createAnalyser()
 meter.fftSize=2048;meter.smoothingTimeConstant=0
 ctx.createMediaStreamSource(mic).connect(meter)
 const freqs=[650,1100,850,1350],start=ctx.currentTime+.8
 const background=[],hits=[0,0,0,0]
 for(const [i,hz] of freqs.entries()){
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
 if(elapsed>2.65){
 const count=hits.filter(n=>n>=3).length
 result.textContent='پایان آزمون • '+count+' از ۴ بوق در میکروفون شناسایی شد. '+(count===4?'مسیر صوتی پاسخ داد.':'میزان صدا و انتخاب دستگاه را بررسی کنید.')
 closeTest()
 }else current.timer=setTimeout(tick,20)
 }
 tick()
 }catch(e){if(session===current){result.textContent='آزمون اجرا نشد. '+e.name;closeTest()}}
}
