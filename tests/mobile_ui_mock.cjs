const {chromium}=require('playwright')
const assert=require('node:assert/strict')

const base='http://127.0.0.1:8771'
async function pageFor(browser, mode){
 const page=await browser.newPage({viewport:{width:390,height:810}})
 page.setDefaultTimeout(5000)
 await page.addInitScript(()=>{
  class Context {
   constructor(){this.sampleRate=16000;this.currentTime=1;this.destination={};this.audioWorklet={addModule:async()=>{}}}
   resume(){return Promise.resolve()}
   close(){return Promise.resolve()}
   createMediaStreamSource(){return {connect(){}}}
  }
  window.AudioContext=Context
  window.AudioWorkletNode=class {constructor(){this.port={onmessage:null}} connect(){}}
  Object.defineProperty(navigator,'mediaDevices',{value:{getUserMedia:async()=>({getTracks:()=>[{stop(){}}]})}})
 })
 await page.route(base+'/**',route=>{
  const file={'/':'mobile.html','/mobile.js':'mobile.js','/capture.js':'capture.js'}[new URL(route.request().url()).pathname]
  return file?route.fulfill({path:'src/'+file}):route.abort()
 })
 let socket
 let submissions=0
 await page.routeWebSocket('ws://127.0.0.1:8771/live',ws=>{
  socket=ws
  ws.onMessage(message=>{
   if(message==='preview'||message==='ready-preview')
    ws.send(JSON.stringify({preview:{sku:'F15',quantity:50},nonce:'fixture'}))
   if(typeof message==='string'&&message.startsWith('review:')){
    submissions++
    if(message==='review:fixture')ws.send('queued:123456789a')
   }
  })
  ws.send('ready')
 })
 await page.goto(base+'/')
 await page.check('#consent')
 await page.click('#live')
 await page.waitForFunction(()=>!document.querySelector('#preview').hidden)
 return {page,get socket(){return socket},get submissions(){return submissions},mode}
}

;(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true})
 try{
  const flow=await pageFor(browser,'correction')
  const {page}=flow
  const say=async(role,text)=>flow.socket.send(JSON.stringify({role,text}))
  const expect=text=>page.waitForFunction(t=>document.querySelector('#say').textContent.includes(t),text)
  await expect('I need fifteen')
  await say('user','I need fifteen units of filter fifteen.')
  await say('assistant','You want 15 units of filter 15.')
  await say('assistant','Is that correct?')
  await expect('Actually')
  await say('user','Actually,')
  await say('user','make it 50 units.')
  await say('assistant','You want 15 units of filter 50. Is that correct?')
  await expect('I need fifty')
  await say('user','I need fifty units of filter fifteen.')
  await say('assistant','You want 50 units of filter 15. Is that correct?')
  await expect('Yes,')
  await say('user','Yes')
  await page.click('#preview')
  await page.locator('#review').waitFor()
  assert.equal(await page.innerText('#line'),'F15 × 50 each')
  await page.click('#review')
  await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('123456789a'))
  assert.equal(flow.submissions,1)
  await page.close()

  for(const [state,label] of Object.entries({multiple:'چند کالا',ambiguous:'مشخص نشد',cancelled:'لغو کردید',handoff:'اپراتور',unverified:'تطبیق نداشتند'})){
   const blocked=await pageFor(browser,state)
   blocked.socket.send(state)
   await blocked.page.locator('#status').filter({hasText:label}).waitFor()
   assert.ok(await blocked.page.isHidden('#review'))
   assert.equal(blocked.submissions,0,state)
   await blocked.page.close()
  }
  console.log('PASS mocked mobile correction, exact readback, one review; five refusal states made zero submissions')
 }finally{await browser.close()}
})().catch(error=>{console.error(error);process.exit(1)})
