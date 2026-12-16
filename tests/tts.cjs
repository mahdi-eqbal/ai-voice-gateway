const {chromium}=require('playwright'),assert=require('node:assert')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true})
 try{
 const p=await b.newPage({viewport:{width:360,height:800},isMobile:true})
 await p.addInitScript(()=>{
 window.sent=[]
 const stub=new EventTarget()
 stub.getVoices=()=>[{name:'cloud',lang:'en-US',localService:false},...(window.local?[{name:'test',lang:'en-GB',localService:true}]:[])]
 stub.speak=u=>{sent.push(u.voice.name);window.bad?u.onerror():u.onend()}
 stub.cancel=()=>{}
 Object.defineProperty(window,'speechSynthesis',{value:stub})
 window.SpeechSynthesisUtterance=class{constructor(t){this.text=t}}
 })
 await p.goto('http://127.0.0.1:8771/talk')
 assert(await p.isDisabled('#preview'))
 await p.evaluate(()=>{window.local=true;speechSynthesis.dispatchEvent(new Event('voiceschanged'))})
 await p.click('#preview')
 assert.deepEqual(await p.evaluate(()=>sent),['test'])
 await p.evaluate(()=>window.bad=true)
 await p.click('#preview')
 assert(!await p.isDisabled('#mic'))
 await p.selectOption('#voices','')
 assert(await p.isDisabled('#preview'))
 assert.equal(await p.locator('#voices option').count(),2)
 console.log('PASS mocked voice selection, cloud filtered, async discovery, preview, error recovery, PC selection')
 }finally{await b.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})
