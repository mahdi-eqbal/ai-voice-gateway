const {chromium}=require('playwright')
const assert=require('node:assert/strict')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']})
 try{
 for(const [status,label] of Object.entries({multiple:'چند کالا',ambiguous:'مشخص نشد',cancelled:'لغو کردید',handoff:'اپراتور',unverified:'تطبیق نداشتند'})){
 const p=await b.newPage({viewport:{width:390,height:810}})
 p.setDefaultTimeout(5000)
 let submissions=0
 await p.routeWebSocket('ws://127.0.0.1:8771/live',ws=>{
 ws.onMessage(msg=>{
 if(msg==='preview')ws.send(status)
 if(typeof msg==='string'&&msg.startsWith('review:'))submissions++
 })
 ws.send('ready')
 })
 await p.goto('http://127.0.0.1:8771/')
 await p.check('#freeTalk')
 await p.check('#consent')
 await p.click('#live')
 await p.click('#preview')
 await p.locator('#status').filter({hasText:label}).waitFor()
 assert.ok(await p.isHidden('#review'))
 assert.equal(submissions,0)
 await p.close()
 }
 console.log('PASS 5 mobile refusal states without submission')
 }finally{await b.close()}
})()
