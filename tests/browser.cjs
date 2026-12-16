const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),assert=require('node:assert')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--use-file-for-fake-audio-capture='+path.resolve('runtime/clip0.wav')]})
 try{
 const page=await b.newPage()
 page.setDefaultTimeout(8500)
 page.on('pageerror',e=>console.error(e.message))
 await page.route('**/*',r=>r.request().url().startsWith('http://127.0.0.1:8765/')||r.request().url().startsWith('blob:')?r.continue():r.abort())
 page.on('console',m=>console.log(m.text().slice(0,150)))
 await page.goto('http://127.0.0.1:8765/')
 await page.fill('#key',fs.readFileSync('runtime/caller.key','utf8'))
 await page.evaluate(()=>{
 window.samples=[]
 const a=document.querySelector('audio')
 a.addEventListener('playing',()=>window.samples.push(performance.now()))
 })
 page.on('response',r=>console.log(r.status(),r.url().slice(0,40)))
 if(process.argv.includes("--stream"))await page.evaluate(bytes=>{
 navigator.mediaDevices.getUserMedia=async()=>{
 const ctx=new AudioContext(),dest=ctx.createMediaStreamDestination(),s=ctx.createBufferSource()
 s.buffer=await ctx.decodeAudioData(Uint8Array.from(atob(bytes),c=>c.charCodeAt(0)).buffer)
 s.connect(dest);await ctx.resume();s.start(ctx.currentTime+.25)
 s.onended=()=>window.ended=performance.now()
 return dest.stream
 }
},fs.readFileSync('runtime/clip0.wav').toString('base64'))
console.log(await page.evaluate(()=>typeof document.querySelector('#mic').onclick))
await page.click('#mic')
 await page.waitForTimeout(1000);console.log(await page.textContent('#error'),await page.textContent('#mic'),await page.textContent('#result'))
 await page.waitForFunction(()=>window.samples.length>0)
 const observed=await page.textContent('#result')
 console.log('Fake device',observed,await page.evaluate(()=>window.samples[0]-window.ended))
 const delay=await page.evaluate(async()=>{
 const a=document.querySelector('audio'),t=performance.now()
 const done=new Promise(resolve=>a.addEventListener('pause',()=>resolve(performance.now()-t),{once:true}))
 document.querySelector('#stop').click();return done
 })
 console.log('UI pause event ms',delay)
 await page.fill('#text','quote filter')
 await page.click('#draft')
 await page.waitForFunction(()=>window.samples.length>1)
 assert.match(await page.textContent('#result'),/callback/)
 await page.setInputFiles('#file','runtime/clip3.wav')
 await page.waitForFunction(()=>window.samples.length>2)
 assert.match(await page.textContent('#result'),/F50 × 2/)
 await page.click('#yes')
 await page.waitForFunction(()=>window.samples.length>3)
 assert.match(await page.textContent('#result'),/confirmed/)
 await page.fill('#key','')
 await page.screenshot({path:'evidence/browser.png',fullPage:true})
 console.log('PASS clarification WAV read-back and confirmation with playing events')
 assert.match(observed,/F15 × 15/)
 }finally{await b.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})




