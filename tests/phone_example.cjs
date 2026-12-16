const {chromium}=require('playwright'),fs=require('fs'),assert=require('node:assert')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true})
 try{
 const p=await b.newPage({viewport:{width:360,height:800},isMobile:true,hasTouch:true})
 p.setDefaultTimeout(18000)
 const errors=[];p.on('pageerror',e=>errors.push(e.message))
 await p.goto('http://127.0.0.1:8771/talk')
 await p.click('#example')
 await p.waitForFunction(()=>document.querySelector('#summary').textContent.includes('F15 × 50 each'))
 await p.evaluate(async bytes=>{
 const wav=Uint8Array.from(atob(bytes),c=>c.charCodeAt(0))
 navigator.mediaDevices.getUserMedia=async()=>{
 const ctx=new AudioContext({sampleRate:16000}),dest=ctx.createMediaStreamDestination(),s=ctx.createBufferSource()
 s.buffer=await ctx.decodeAudioData(wav.buffer.slice(0))
 s.connect(dest);await ctx.resume();s.start(ctx.currentTime+.2)
 return window.input=dest.stream
 }
 },fs.readFileSync('runtime/test-yes.wav').toString('base64'))
 const r=p.waitForResponse(r=>r.url().endsWith('/practice'))
 await p.click('#mic')
 const result=await (await r).json()
 assert.equal(result.phase,'review')
 assert.equal(result.turn,5)
 assert(await p.evaluate(()=>!window.input.active))
 await p.waitForFunction(()=>!document.querySelector('#mic').disabled)
 console.log('PASS isolated F15 x 50 readback, synthetic yes correct, playback and mic shutdown')
 await p.click('#example')
 await p.waitForFunction(()=>!document.querySelector('#mic').disabled)
 await p.route('**/practice',route=>{
 const data=Buffer.from(route.request().postDataBuffer())
 data.fill(0,44)
 return route.continue({postData:data})
 })
 await p.click('#mic')
 await p.waitForFunction(()=>!document.querySelector('#mic').disabled)
 await p.waitForFunction(()=>!document.querySelector('#manual').hidden)
 assert((await p.textContent('#why')).includes('پایین'))
 assert((await p.textContent('#summary')).includes('50'))
 await p.click('#manual')
 assert((await p.textContent('#status')).includes('تأیید صوتی انجام نشد'))
 assert.deepEqual(errors,[])
 console.log('PASS silent input, diagnostic, preserved quantity and manual exit')
 }finally{await b.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})

