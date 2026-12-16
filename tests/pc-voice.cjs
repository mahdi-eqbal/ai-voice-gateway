const {chromium}=require('playwright'),fs=require('fs'),assert=require('node:assert')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking']})
 try{
 const p=await b.newPage({viewport:{width:360,height:800},isMobile:true,hasTouch:true})
 p.on('pageerror',e=>console.error(e.message))
 await p.goto('http://127.0.0.1:8771/talk')
 await p.evaluate(()=>{
 navigator.mediaDevices.getUserMedia=async()=>{
 const ctx=new AudioContext({sampleRate:16000})
 const dest=ctx.createMediaStreamDestination(),s=ctx.createBufferSource()
 s.buffer=await ctx.decodeAudioData(Uint8Array.from(atob(window.bytes),c=>c.charCodeAt(0)).buffer)
 s.connect(dest);await ctx.resume();s.start(ctx.currentTime+.25)
 return window.input=dest.stream
 }
 })
 await p.selectOption('#voices','')
 for(const i of [0]){
 await p.evaluate(bytes=>window.bytes=bytes,fs.readFileSync('runtime/dialog'+i+'.wav').toString('base64'))
 const response=p.waitForResponse(r=>r.url().endsWith('/practice'),{timeout:14000})
 await p.click('#mic')
 const res=await response
 assert.equal(res.status(),200)
 const d=await res.json()
 console.log(d.turn,d.heard,d.phase,d.prompt)
 assert.equal(d.phase,['product','quantity','readback','readback','','review'][i])
 assert(await p.evaluate(()=>!window.input.active))
 await p.waitForFunction(()=>!document.querySelector('#mic').disabled,null,{timeout:15000})
 }
 await p.click('#stop')
 assert.equal(await p.textContent('#heard'),'')
 console.log('PASS one PC voice turn, mic stopped, replies played, reset')
 }finally{await b.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})

