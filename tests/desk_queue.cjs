const {chromium}=require('playwright')
const assert=require('node:assert/strict')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true})
 try{
 const p=await b.newPage()
 await p.route('http://127.0.0.1:8765/**',async r=>{
  const u=new URL(r.request().url()),path=u.pathname
  const file={'/':'src/index.html','/desk.css':'src/desk.css','/ui.js':'src/ui.js'}[path]
  if(file)return r.fulfill({path:file})
  if(path==='/v1/queue')return r.fulfill({json:[
   {ticket:'1234567890-aa',status:'callback',source:'need operator',owner:'desk',fields:null,review_reason:'catalog_unverified'},
   {ticket:'f8ebf14ee7-bb',status:'verified',source:'quote F15 50 each',owner:'desk',fields:{sku:'F15',quantity:50,unit:'each'}},
   {ticket:'cancel-33',status:'cancelled',source:'cancel',owner:null,fields:null}
  ]})
  return r.fulfill({status:404})
 })
 await p.goto('http://127.0.0.1:8765/')
 await p.fill('#key','synthetic-test-key')
 await p.click('#refresh')
 await p.locator('#queue section').nth(2).waitFor()
 assert.match(await p.innerText('#queueCount'),/3 of 3.*1 need review/)
 await p.check('#unverified')
 assert.equal(await p.locator('#queue section').count(),1)
 assert.match(await p.innerText('#queue'),/Product unverified/)
 await p.uncheck('#unverified')
 await p.fill('#queueSearch','f8ebf14ee7')
 assert.equal(await p.locator('#queue section').count(),1)
 assert.match(await p.locator('#queue').innerText(),/F15 × 50 each/)
 await p.fill('#queueSearch','')
 await p.selectOption('#queueStatus','callback')
 assert.equal(await p.locator('#queue section').count(),1)
 assert.match(await p.locator('#queue').innerText(),/Needs human review/)
 await p.selectOption('#queueStatus','')
 await p.fill('#queueSearch','missing')
 assert.equal(await p.locator('#queue section').count(),0)
 assert.match(await p.innerText('#queueCount'),/0 of 3/)
 console.log('PASS mock desk queue search, status, count and empty state')
 }finally{await b.close()}
})()
