const {chromium}=require('playwright'),fs=require('fs'),assert=require('node:assert')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking']})
 try{
 const p=await b.newPage()
 const transcript=[]
 p.on('response',async r=>{if(r.url().endsWith('/turn'))transcript.push(await r.json())})
 await p.goto('http://127.0.0.1:8765/')
 await p.fill('#key',fs.readFileSync('runtime/caller.key','utf8'))
 await p.check('#guided')
 const expected=JSON.parse(fs.readFileSync('fixtures/dialog.json'))
 await p.evaluate(()=>{
 window.plays=0
 document.querySelector('audio').onplaying=()=>window.plays++
 navigator.mediaDevices.getUserMedia=async()=>{
 const ctx=new AudioContext({sampleRate:16000})
 const dest=ctx.createMediaStreamDestination(),s=ctx.createBufferSource()
 s.buffer=await ctx.decodeAudioData(Uint8Array.from(atob(window.bytes),c=>c.charCodeAt(0)).buffer)
 s.connect(dest);await ctx.resume();s.start(ctx.currentTime+.2)
 return dest.stream
 }
 })
 for(let i=0;i<expected.length;i++){
 await p.evaluate(bytes=>window.bytes=bytes,fs.readFileSync('runtime/dialog'+i+'.wav').toString('base64'))
 await p.click('#mic')
 await p.waitForFunction(i=>window.plays>i,i,{timeout:9000})
 assert(await p.isDisabled('#yes'))
 console.log(i,await p.textContent('#heard'),await p.textContent('#result'))
 }
 await p.evaluate(()=>document.querySelector('#key').value='')
 await p.screenshot({path:'evidence/conversation.png',fullPage:true})
 fs.writeFileSync('evidence/browser-dialog.json',JSON.stringify(transcript,null,2))
 assert.equal(transcript.length,7)
 for(let i=0;i<7;i++){
 const s=transcript[i]
 assert.equal(s.ticket,transcript[0].ticket)
 assert.equal(s.phase==='readback'?s.fields.sku+' '+s.fields.quantity:s.phase,expected[i][1])
 }
 }finally{await b.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})
