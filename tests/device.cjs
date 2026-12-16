const {chromium}=require('playwright'),assert=require('node:assert')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true})
 try{
 const page=await b.newPage(),requests=[]
 page.on('request',r=>requests.push(r.url()))
 await page.goto('http://127.0.0.1:8765/device')
 await page.evaluate(()=>{
 const Native=AudioContext
 window.AudioContext=class extends Native{
 constructor(){
 super()
 const dest=this.createMediaStreamDestination()
 const native=this.createGain.bind(this)
 this.createGain=()=>{
 const g=native()
 const connect=g.connect.bind(g)
 g.connect=node=>connect(node===this.destination?dest:node)
 return g
 }
 navigator.mediaDevices.getUserMedia=async()=>dest.stream
 window.testStream=dest.stream
 }
 }
 })
 await page.click(process.argv.includes('--silent')?'#check':'#start')
 await page.waitForFunction(()=>!document.querySelector('#start').disabled,null,{timeout:8000})
 const output=await page.textContent('#result')
 console.log(output)
 assert(output.includes(process.argv.includes('--silent')?'سکوت دیجیتال':'4 از ۴'))
 assert(await page.evaluate(()=>!window.testStream.active))
 assert(requests.every(url=>['device','device.js','desk.css'].includes(url.split('/').pop())))
 console.log('PASS synthetic loopback, microphone stopped, static assets only')
 }finally{await b.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})

