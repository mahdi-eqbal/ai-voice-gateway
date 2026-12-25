const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('fs')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true})
 try{
 const d=await b.newPage(),g=await b.newPage(),base='http://127.0.0.1:8765'
 for(const p of [d,g])p.setDefaultTimeout(5500)
 const key=role=>fs.readFileSync('runtime/'+role+'.key','utf8').trim()
 await d.goto(base)
 assert.equal((await (await d.request.get(base+'/health')).json()).mode,'FIXTURE')
 await d.fill('#key',key('desk'))
 const [res]=await Promise.all([d.waitForResponse(r=>r.url().endsWith('/v1/invite')),d.click('#invite')])
 const {link,invitation}=await res.json()
 const headers={'X-Demo-Token':link.split('#')[1]}
 const submit=data=>g.request.post(base+'/guest/request',{headers,data})
 const url=base+'/v1/invite/'+invitation+'/revoke'
 try{
 assert.equal((await d.request.get(base+'/v1/invitations',{headers:{'X-Lab-Key':key('caller')}})).status(),403)
 assert.equal((await d.request.post(url,{headers:{'X-Lab-Key':key('verifier')},data:{}})).status(),403)
 for(const action of ['submit','voice_review'])for(const partial of [{},{sku:'F15'},{quantity:50}]){
   assert.equal((await submit({action,revision:0,...partial})).status(),422)
 }
 await g.goto(base+link)
 await g.getByText('Change to 50 units').click()
 await g.getByText('Send for read-back').click()
 await g.getByText('Confirm this line').waitFor()
 const get=async()=> (await g.request.get(base+'/guest/request',{headers})).json()
 const s=await get()
 assert.equal(s.sku,'F15');assert.equal(s.quantity,50)
 assert.equal((await submit({action:'cancel',revision:0})).status(),409)
 g.once('dialog',a=>a.accept())
 await g.getByText('Cancel enquiry').click()
 await g.getByText('No further review').waitFor()
 assert.equal((await get()).status,'cancelled')
 await d.reload()
 await d.fill('#key',key('desk'))
 await d.click('#access summary')
 d.once('dialog',a=>a.accept())
 await d.locator('#inviteRows p').filter({hasText:s.reference}).locator('button').click()
 await d.getByText(/Guest access ended/).waitFor()
 await g.getByText('Refresh status').click()
 await g.getByText('Ask the desk for a new invitation').waitFor()
 await d.fill('#queueSearch',s.reference)
 await d.click('#refresh')
 await d.locator('#queue').getByText(/Cancelled/).waitFor()
 console.log('PASS incomplete input, stale cancellation, revocation, preserved history')
 }finally{await d.request.post(url,{headers:{'X-Lab-Key':key('desk')},data:{}})}
 }finally{await b.close()}
})()
