const {chromium}=require('playwright'),assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true})
 try{
 const p=await browser.newPage({viewport:{width:390,height:844}})
 p.setDefaultTimeout(4000)
 let writes=0,release,desk=true
 const wait=new Promise(r=>release=r)
 await p.route('**/v1/**',async route=>{
   const req=route.request(),url=new URL(req.url())
   if(req.method()!=='GET'){writes++;return route.abort()}
   if(url.pathname==='/v1/queue')return route.fulfill({json:[{ticket:'sample',status:'callback',rev:1,...(desk?{followup:{}}:{})}]})
   if(url.pathname==='/v1/search_product'){
     const sku=url.searchParams.get('sku')
     if(sku==='F15')await wait
     return route.fulfill({json:{sku:sku==='V20'?'F15':sku,unit:'each',catalog:1,name:'sample'}})
   }
   return route.fulfill({json:{}})
 })
 await p.goto('http://127.0.0.1:8765/')
 await p.fill('#key','synthetic')
 await p.click('#refresh')
 await p.getByText('Correct',{exact:true}).click()
 const box=p.locator('.correction'),save=box.getByText('Save for read-back')
 await box.locator('input').fill('15')
 const preview=async code=>{
  await box.locator('select').selectOption(code)
  await box.getByText('Preview line').click()
 }
 await preview('F15')
 await box.getByText(/Checking sample/).waitFor()
 await preview('F50')
 await box.getByText(/F50 × 15/).waitFor()
 const old=p.waitForResponse(r=>r.url().includes('sku=F15'))
 release()
 await (await old).finished()
 assert.match(await box.innerText(),/F50 × 15/)
 assert(await box.evaluate(e=>e.scrollWidth<=e.clientWidth))
 await preview('V20')
 await box.getByText(/Catalogue check unavailable/).waitFor()
 assert(await save.isDisabled())
 await p.fill('#key','')
 assert.equal(await box.count(),0)
 desk=false
 await p.fill('#key','verifier')
 await p.click('#refresh')
 await p.getByText('Tracking code sample').waitFor()
 assert.equal(await p.getByText('Correct',{exact:true}).count(),0)
 assert.equal(writes,0)
 console.log('PASS stale lookup, wrong product, narrow screen, logout and verifier')
 }finally{await browser.close()}
})()
