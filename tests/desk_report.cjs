const {chromium}=require('playwright'),fs=require('fs'),assert=require('node:assert/strict')
;(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true})
 try{
 const p=await browser.newPage()
 p.setDefaultTimeout(6000)
 const base='http://127.0.0.1:8765'
 const key=r=>fs.readFileSync('runtime/'+r+'.key','utf8').trim()
 const post=async(role,path,data)=>p.request.post(base+'/v1/'+path,{headers:{'X-Lab-Key':key(role)},data})
 await p.goto(base)
 assert.equal((await (await p.request.get(base+'/health')).json()).mode,'FIXTURE')
 const ticket=crypto.randomUUID()
 const start=await (await post('caller','turn',{ticket,event:crypto.randomUUID(),previous:0,action:'human'})).json()
 try{
 assert.equal((await post('desk','tasks/'+ticket,{team:'Service',task:'Check callback',minutes:15,rev:1,version:0,account:'LAB-002'})).status(),200)
 await p.fill('#key',key('desk'))
 await p.click('#management summary')
 await p.click('#metrics')
 await p.click('#soon')
 await p.getByText('Tracking code '+ticket).waitFor()
 const [dl]=await Promise.all([p.waitForEvent('download'),p.click('#export')])
 const csv=fs.readFileSync(await dl.path(),'utf8')
 assert.match(csv,/tasks,due_within_15_min,[1-9]/)
 assert.match(csv,/teams,Service_open,/)
 assert.match(csv,/illustrative_gbp,base_cost,/)
 assert(!csv.includes(ticket)&&!csv.includes('LAB-002')&&!csv.includes(key('desk')))
 await dl.delete()
 }finally{
 assert.equal((await post('caller','turn',{ticket,event:crypto.randomUUID(),previous:1,action:'cancel',binding:start.binding})).status(),200)
 }
 await p.click('#refresh')
 await p.getByText('Tracking code '+ticket).waitFor({state:'detached'})
 await p.fill('#key','')
 assert(await p.isDisabled('#export')&&await p.isHidden('#deadlines'))
 console.log('PASS local deadline filtering, CSV, cancellation, access reset',ticket)
 }finally{await browser.close()}
})()
