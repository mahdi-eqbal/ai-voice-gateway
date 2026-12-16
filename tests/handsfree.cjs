const {chromium}=require('playwright'),fs=require('fs'),assert=require('node:assert')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking']})
 try{
 const p=await b.newPage(),states=[]
 p.on('response',async r=>{if(r.url().endsWith('/turn'))states.push(await r.json())})
 await p.goto('http://127.0.0.1:8765/')
 await p.fill('#key',fs.readFileSync('runtime/caller.key','utf8'))
 await p.evaluate(inputs=>{
 window.opens=0;window.played=0
 document.querySelector('audio').addEventListener('ended',()=>window.played++)
 navigator.mediaDevices.getUserMedia=async()=>{
 const ctx=new AudioContext({sampleRate:16000}),dest=ctx.createMediaStreamDestination(),s=ctx.createBufferSource()
 s.buffer=await ctx.decodeAudioData(Uint8Array.from(atob(inputs[window.opens++]),c=>c.charCodeAt(0)).buffer)
 s.connect(dest);await ctx.resume();s.start(ctx.currentTime+.25)
 return dest.stream
 }
 },Array.from({length:6},(_,i)=>fs.readFileSync('runtime/dialog'+i+'.wav').toString('base64')))
 await p.click('#auto')
 await p.waitForFunction(()=>!document.querySelector('#auto').disabled,null,{timeout:100000})
 const summary=await p.evaluate(()=>({opens,played,error:document.querySelector('#error').textContent}))
 console.log(summary,states.map(s=>s.phase))
 assert.equal(summary.opens,6);assert.equal(summary.played,6)
 assert.equal(states[5].phase,'review')
 assert.deepEqual(states.map(s=>s.phase),['product','quantity','readback','readback','readback','review'])
 assert.equal(states[5].fields.sku,'V20');assert.equal(states[5].fields.quantity,50)
 assert(await p.isDisabled('#yes'))
 await p.evaluate(()=>document.querySelector('#key').value='')
 await p.screenshot({path:process.argv.includes('--regression')?'evidence/guided-latest.png':'evidence/guided.png',fullPage:true})
 fs.writeFileSync(process.argv.includes('--regression')?'evidence/live-regression.json':'evidence/handsfree.json',JSON.stringify({summary,states},null,2))
 }finally{await b.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})

