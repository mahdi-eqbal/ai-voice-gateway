const {chromium}=require('playwright')
const assert=require('node:assert/strict')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']})
 try{
 const p=await b.newPage({viewport:{width:390,height:810}})
 p.on('pageerror',e=>console.log(e.message));p.on('console',m=>console.log(m.text().slice(0,120))); await p.route('http://127.0.0.1:8771/**',r=>{
 const file={'/':'mobile.html','/mobile.js':'mobile.js','/capture.js':'capture.js'}[new URL(r.request().url()).pathname]
 return file?r.fulfill({path:'src/'+file}):r.abort()
 })
 await p.routeWebSocket('ws://127.0.0.1:8771/live',ws=>{
 ws.send('ready')
 for(const [role,text] of [['user','Actually,'],['user','make it 50 units.'],['assistant','Filter 15?']])ws.send(JSON.stringify({role,text}))
 })
 await p.goto('http://127.0.0.1:8771/')
 await p.check('#freeTalk')
 assert.ok(await p.isHidden('#script'))
 await p.check('#consent')
 await p.click('#live')
 await p.waitForSelector('#log p:nth-child(2)',{timeout:5000}).catch(async e=>{throw Error(await p.locator('#status').innerText())})
 assert.deepEqual(await p.locator('#log p').allTextContents(),['You: Actually, make it 50 units.','AI: Filter 15?'])
 assert.match(await p.innerText('#say'),/Valve 20/)
 assert.ok(await p.isDisabled('#freeTalk'))
 await p.click('#stop')
 await p.uncheck('#freeTalk')
 assert.ok(await p.isVisible('#script'))
 assert.equal(await p.locator('#log p').count(),0)
 console.log('PASS mock mobile UI grouping and clear')
 }finally{await b.close()}
})()



