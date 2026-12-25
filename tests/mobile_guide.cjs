const {chromium}=require('playwright')
const assert=require('node:assert/strict')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']})
 try{
 const p=await b.newPage({viewport:{width:390,height:810}})
 p.setDefaultTimeout(5000)
 let socket
 await p.route('http://127.0.0.1:8771/**',r=>{
 const file={'/':'mobile.html','/mobile.js':'mobile.js','/capture.js':'capture.js'}[new URL(r.request().url()).pathname]
 return file?r.fulfill({path:'src/'+file}):r.abort()
 })
 await p.routeWebSocket('ws://127.0.0.1:8771/live',ws=>{
 socket=ws
 ws.onMessage(msg=>{
 if(msg==='preview'||msg==='ready-preview')ws.send(JSON.stringify({preview:{sku:'F15',quantity:50},nonce:'test'}))
 if(msg==='review:test')ws.send('queued:123456789a')
 })
 ws.send('ready')
 })
 await p.goto('http://127.0.0.1:8771/')
 await p.check('#consent');await p.click('#live')
 await p.locator('#preview').waitFor()
 const say=async(role,text)=>socket.send(JSON.stringify({role,text}))
 const expect=async t=>{
 await p.waitForFunction(t=>document.querySelector('#say').textContent.includes(t),t)
 assert.ok(await p.locator('#say').isVisible())
 assert.ok((await p.locator('#say').boundingBox()).y<480)
 }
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
 if(process.argv.includes('--offer'))socket.send('offer-preview');else if(process.argv.includes('--auto'))socket.send('auto-preview');else await p.click('#preview')
 await p.locator('#review').waitFor()
 assert.equal(await p.innerText('#line'),'F15 × 50 each')
 await p.click('#review')
 await p.locator('#summary').waitFor({state:'hidden'})
 assert.match(await p.innerText('#status'),/123456789a/)
 console.log('PASS mobile 390px guide, incorrect readback, correction, preview and mocked receipt')
 }finally{await b.close()}
})()


