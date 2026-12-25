const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const fs=require('node:fs')
const base='http://127.0.0.1:8765'
async function exercise(){
 const browser=await chromium.launch({channel:'chrome',headless:true})
 try{
  const desk=await browser.newPage()
  desk.setDefaultTimeout(5000)
  await desk.goto(base)
  assert.deepEqual(await (await desk.request.get(base+'/health')).json(),{db:1,mode:'FIXTURE'})
  await desk.fill('#key',fs.readFileSync('runtime/desk.key','utf8').trim())
  await desk.click('#management summary')
  await desk.click('#metrics')
  await desk.waitForSelector('#distribution progress')
  const total=Number(await desk.locator('#totals strong').first().innerText())
  assert.equal(await desk.locator('progress').evaluateAll(bars=>bars.reduce((sum,b)=>sum+b.value,0)),total)
  assert.equal((await desk.request.get(base+'/v1/dashboard')).status(),403)
  console.log('PASS dashboard',total)
  await desk.click('#invite')
  await desk.waitForSelector('#guestLink:visible')
  const guest=await browser.newPage({viewport:{width:390,height:844}})
  guest.setDefaultTimeout(10000)
  await guest.addInitScript(()=>{
   const clips=[0,1,2,3,5]
   navigator.mediaDevices.getUserMedia=async()=>{
    const audio=new AudioContext({sampleRate:16000})
    const source=audio.createBufferSource()
    const output=audio.createMediaStreamDestination()
    source.buffer=await audio.decodeAudioData(await (await fetch('/guest/sample/'+clips.shift())).arrayBuffer())
    source.connect(output)
    source.start(audio.currentTime+.25)
    return output.stream
   }
  })
  await guest.goto(process.argv.includes('--portal')?await desk.getAttribute('#portalLink','href'):base+await desk.getAttribute('#guestLink','href'))
  await guest.getByText('Start live voice demo').click()
  const handsfree=process.argv.includes('--handsfree')
  let first=true
  for(const phase of ['product','quantity','readback','readback','review']){
   const next=guest.waitForResponse(r=>r.url().includes('/guest/voice?'),{timeout:22000})
   if(!handsfree||first)await guest.getByText(handsfree?'Hands-free conversation':'Speak',{exact:true}).click()
   first=false
   const data=await (await next).json()
   assert.equal(Buffer.from(data.audio,'base64').subarray(0,4).toString(),'RIFF')
   console.log(data.phase,data.slots)
   assert.equal(data.phase,phase)
  }
  await guest.getByText('F15 × 50 each',{exact:true}).waitFor()
  await guest.getByText('Send to desk for review').click()
  await guest.getByText('Refresh status').waitFor()
  const ref=(await guest.innerText('#reference')).split(' ')[1]
  await desk.fill('#queueSearch',ref)
  await desk.click('#refresh')
  await desk.getByText(/Guest voice proposal for review: F15 x 50 each/).waitFor()
  await desk.getByText('Turn history',{exact:true}).click()
  await desk.locator('#queue li').waitFor()
  assert.equal(await desk.locator('#queue li').count(),1)
  assert.equal(await desk.locator('#queue li button').count(),0)
  console.log('PASS live synthetic microphone to desk',ref)
  guest.once('dialog',dialog=>dialog.accept())
  await guest.getByText('Cancel enquiry').click()
  await guest.getByText('No further review').waitFor()
  desk.once('dialog',dialog=>dialog.accept())
  await desk.click('#revoke')
  await desk.getByText(/Guest access ended/).waitFor()
 }finally{await browser.close()}
}
exercise().catch(e=>{console.error(e.name,e.message.split('\n')[0]);process.exitCode=1})
