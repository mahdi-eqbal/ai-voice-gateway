const {chromium}=require('playwright'),fs=require('fs'),assert=require('node:assert/strict')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true})
 try{
 const p=await b.newPage(),base='http://127.0.0.1:8765'
 p.setDefaultTimeout(5000)
 const key=r=>fs.readFileSync('runtime/'+r+'.key','utf8').trim()
 assert.equal((await (await p.request.get(base+'/health')).json()).mode,'FIXTURE')
 await p.goto(base)
 const rows=async role=>{
 const res=await p.request.get(base+'/v1/queue',{headers:{'X-Lab-Key':key(role),'X-Queue-View':'index'}})
 assert.equal(res.status(),200)
 return res.json()}
 assert((await rows('verifier')).every(s=>!('voicemail' in s)))
 const all=await rows('desk')
 const review=all.filter(s=>s.voicemail?.review)
 assert(review.length>0)
 await p.fill('#key',key('desk'))
 await p.click('#refresh')
 await p.waitForFunction(()=>document.querySelector('#taskFilter optgroup'))
 for(const [v,subset] of [['all',review],['free',review.filter(s=>!s.followup.team)],['late',review.filter(s=>s.voicemail.overdue)]]){
 await p.selectOption('#taskFilter','Mail:'+v)
 assert.equal(parseInt(await p.innerText('#queueCount')),subset.length)
 assert.equal(await p.locator('.mailReview').count(),Math.min(subset.length,25))
 console.log(v,subset.length)
 }
 await p.click('#management summary')
 await p.click('#metrics')
 const late=review.filter(s=>s.voicemail.overdue).length
 const btn=p.locator('#mailbox button').last()
 assert.equal(await btn.innerText(),'Overdue · '+late)
 await p.selectOption('#taskFilter','')
 await p.locator('#mailbox button').first().click()
 await p.waitForFunction(()=>document.querySelector('#taskFilter').value==='Mail:all')
 assert.equal(parseInt(await p.innerText('#queueCount')),review.length)
 const [download]=await Promise.all([p.waitForEvent('download'),p.click('#export')])
 assert((await fs.promises.readFile(await download.path(),'utf8')).includes('mailbox,desk_review,'+review.length))
 await p.fill('#key','')
 assert.equal(await p.locator('#mailbox button').count(),0)
 assert.equal(await p.locator('.mailReview,#taskFilter optgroup').count(),0)
 console.log('PASS desk-only filters and session reset')
 }finally{await b.close()}
})()
