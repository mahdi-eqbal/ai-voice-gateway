const {chromium}=require('playwright'),fs=require('fs')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking']})
 try{
 const p=await b.newPage()
 await p.goto('http://127.0.0.1:8765/')
 await p.fill('#key',fs.readFileSync('runtime/caller.key','utf8'))
 const rows=[]
 for(let i=0;i<10;i++){
 const bytes=fs.readFileSync('runtime/clip'+i+'.wav').toString('base64')
 const row=await p.evaluate(async bytes=>{
 const audio=document.querySelector('audio')
 let t0,t1,barge=null,previous=!audio.paused
 const ctx=new AudioContext({sampleRate:16000})
 const data=await ctx.decodeAudioData(Uint8Array.from(atob(bytes),c=>c.charCodeAt(0)).buffer)
 const x=data.getChannelData(0)
 const first=x.findIndex(v=>Math.abs(v)>.04),last=x.findLastIndex(v=>Math.abs(v)>.04)
 navigator.mediaDevices.getUserMedia=async()=>{
 const target=ctx.createMediaStreamDestination(),s=ctx.createBufferSource()
 s.buffer=data;s.connect(target)
 await ctx.resume()
 t0=performance.now()+300+first/16
 t1=t0+(last-first)/16
 s.start(ctx.currentTime+.3)
 return target.stream
 }
 if(previous)audio.addEventListener('pause',()=>barge=performance.now()-t0,{once:true})
 const r=await new Promise((resolve,reject)=>{
 const timer=setTimeout(()=>reject(Error('playback timeout')),8500)
 audio.addEventListener('playing',()=>{
 clearTimeout(timer)
 resolve({speechEndToPlaying:performance.now()-t1,barge,previous,display:document.querySelector('#result').textContent})
 },{once:true})
 document.querySelector('#mic').click()
 })
 await ctx.close()
 return r
 },bytes)
 rows.push(row)
 }
 fs.writeFileSync('evidence/latency.json',JSON.stringify({at:new Date(),source:'Chrome Web Audio synthetic, estimated active boundaries to DOM events',rows},null,2))
 console.log(rows.map(r=>[r.speechEndToPlaying,r.barge]))
 }finally{await b.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})
