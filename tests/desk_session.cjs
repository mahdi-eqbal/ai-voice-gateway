const {chromium}=require('playwright'),assert=require('node:assert/strict')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true})
 try{
 const p=await b.newPage()
 await p.goto('http://127.0.0.1:8765/')
 await p.fill('#key','synthetic-A')
 await p.fill('#text','quote V20 2 each')
 let release
 const held=new Promise(resolve=>release=resolve)
 await p.route('**/v1/turn',async route=>{
   await held
   await route.fulfill({json:{rev:1,status:'validated',source:'old draft'}})
 })
 const failed=p.waitForEvent('requestfailed',r=>r.url().endsWith('/turn'),{timeout:5000})
 await Promise.all([p.waitForRequest('**/v1/turn'),p.click('#draft')])
 await p.fill('#key','synthetic-B')
 release()
 await failed
 assert.equal(await p.inputValue('#text'),'')
 assert.equal(await p.innerText('#result'),'')
 assert(await p.isDisabled('#yes')&&await p.isDisabled('#cancelRequest'))
 console.log('PASS stale reply cancelled and controls cleared')
 }finally{await b.close()}
})()
