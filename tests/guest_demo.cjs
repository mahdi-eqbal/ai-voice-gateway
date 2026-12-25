const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const fs=require('node:fs')
const base='http://127.0.0.1:8765'
async function exercise(){
 const rehearsal=process.argv.includes('--rehearsal')
 let revokeUrl,desk
 const browser=await chromium.launch({channel:'chrome',headless:true})
 try{
  desk=await browser.newPage()
  desk.setDefaultTimeout(5000)
  await desk.goto(base)
  assert.deepEqual(await (await desk.request.get(base+'/health')).json(),{db:1,mode:'FIXTURE'})
  const role=async name=>desk.fill('#key',fs.readFileSync('runtime/'+name+'.key','utf8').trim())
  const click=(page,name)=>page.getByRole('button',{name,exact:true}).click()
  async function invite(){
   await role('desk')
   const [created]=await Promise.all([desk.waitForResponse(r=>r.url()===base+'/v1/invite'),desk.click('#invite')])
   if(rehearsal)revokeUrl=base+'/v1/invite/'+(await created.json()).invitation+'/revoke'
   await desk.waitForSelector('#guestLink:visible')
   const page=await browser.newPage({viewport:{width:390,height:844}})
   page.setDefaultTimeout(6000)
   await page.goto(base+await desk.getAttribute('#guestLink','href'))
   await page.waitForSelector('#actions button')
   assert.equal(page.url(),base+'/guest')
   return page
  }
  async function find(ref){
   await desk.fill('#queueSearch',ref)
   await Promise.all([desk.waitForResponse(r=>r.url().endsWith('/v1/queue')),desk.click('#refresh')])
   await desk.waitForSelector('#queue section')
   assert.equal(await desk.locator('#queue section').count(),1)
  }
  const guest=await invite()
  await click(guest,'Play sample call')
  for(let i=0;i<4;i++)await click(guest,'Next turn')
  await click(guest,'Review before sending')
  await click(guest,'Choose another line')
  await guest.selectOption('select',rehearsal?'F15':'V20')
  await guest.fill('input',rehearsal?'15':'2')
  await click(guest,'Send for read-back')
  await guest.getByText(rehearsal?'F15 × 15 each':'V20 × 2 each').waitFor()
  await guest.getByText('Confirm this line').waitFor()
  const ref=(await guest.innerText('#reference')).split(' ')[1]
  await find(ref)
  await click(desk,'Correct')
  await desk.selectOption('.correction select','F15')
  await desk.fill('.correction input','50')
  await click(desk,'Preview line')
  await Promise.all([desk.waitForResponse(r=>r.url().endsWith('/v1/turn')),click(desk,'Save for read-back')])
  await click(guest,'Confirm this line')
  await guest.getByText('Check the latest status').waitFor()
  await click(guest,'Refresh status')
  await guest.getByText('F15 × 50 each').waitFor()
  await click(guest,'Confirm this line')
  await guest.getByText(/Waiting for the demo verifier/).waitFor()
  if(rehearsal){
   guest.once('dialog',d=>d.accept())
   await click(guest,'Cancel enquiry')
   await guest.getByText('No further review').waitFor()
   await find(ref)
   await desk.locator('#queue').getByText(/Cancelled/).waitFor()
   assert.equal(await desk.locator('#queue').getByText('Correct',{exact:true}).count(),0)
   desk.once('dialog',d=>d.accept())
   await desk.click('#revoke')
   await desk.getByText(/Guest access ended/).waitFor()
   await click(guest,'Refresh status')
   await guest.getByText('Ask the desk for a new invitation').waitFor()
   revokeUrl=null
   console.log('PASS synthetic guest and desk, F15 15 to 50, stale rejection, fresh consent, cancellation and revocation')
   return
  }
  for(const [name,action] of [['verifier','verify'],['desk','approve']]){
   await role(name)
   await find(ref)
   await Promise.all([desk.waitForResponse(r=>r.url().endsWith('/v1/turn')),click(desk,action+' (fixture)')])
  }
  await click(guest,'Refresh status')
  await guest.getByText(/Demo review complete/).waitFor()
  await click(desk,'Check P02 receipt')
  await desk.getByText(/No P02 receipt/).waitFor()
  console.log('PASS guest, stale revision, correction, role review, local receipt',ref)
  await find('f0fceabd8a')
  await click(desk,'Check P02 receipt')
  await desk.getByText(/5f8738a88afb4f01809eaee291e41979/).waitFor()
  console.log('PASS prior P02 receipt')
  const audio=await invite()
  await click(audio,'Send sample voicemail')
  await audio.getByText('Refresh status').waitFor({timeout:12000})
  console.log(await audio.innerText('#detail'))
  assert.equal((await guest.request.get(base+'/guest/request')).status(),403)
  assert.equal((await guest.request.get(base+'/v1/queue')).status(),403)
  console.log('PASS anonymous denial')
 }finally{
  try{
   if(revokeUrl)await desk.request.post(revokeUrl,{headers:{'X-Lab-Key':fs.readFileSync('runtime/desk.key','utf8').trim()},data:{}})
  }finally{await browser.close()}
 }
}
exercise().catch(e=>{console.error(e.name,e.stack.split('\n').filter(l=>l.includes('guest_demo.cjs')).slice(0,3));process.exitCode=1})
