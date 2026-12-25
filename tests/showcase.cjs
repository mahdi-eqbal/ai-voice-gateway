const {chromium}=require('playwright'),assert=require('node:assert/strict')
;(async()=>{
const browser=await chromium.launch({channel:'chrome',headless:true})
try{
 const p=await browser.newPage({offline:true,viewport:{width:390,height:844}})
 p.setDefaultTimeout(3000)
 let network=0
 p.on('request',r=>{if(/^https?:/.test(r.url()))network++})
 await p.goto(require('url').pathToFileURL(require('fs').realpathSync('runtime/voice-preview/Start.html')).href)
 async function clip(){
  await p.waitForFunction(()=>document.querySelector('audio').duration>0)
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  await p.locator('audio').evaluate(a=>{a.muted=true;return a.play()})
 }
 for(let i=0;i<5;i++){
  await clip()
  if(i===3)assert.equal(await p.innerText('#qty'),'50 units')
  await p.click('#next')
 }
 assert.match(await p.innerText('#status'),/HOLD/)
 await p.click('#unknown')
 await clip()
 assert.match(await p.innerText('#status'),/callback/)
 assert(!/f0fceabd8a/.test(await p.innerText('#note')))
 await p.click('#cancel')
 assert(await p.locator('audio').evaluate(a=>a.paused&&!a.hasAttribute('src')))
 await p.click('#reset')
 assert.equal(await p.innerText('#product'),'Not selected')
 await p.click('#phone')
 assert.equal(await p.innerText('#status'),'Callback needed')
 await p.click('#next')
 assert.match(await p.innerText('#status'),/Technical.*15 min/)
 await p.click('#next')
 assert.match(await p.innerText('#message'),/Transfer failed/)
 assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true)
 await p.click('#cancel')
 assert.equal(await p.innerText('#status'),'Cancelled')
 await p.click('#reset')
 assert.equal(await p.getAttribute('#phone','aria-pressed'),'false')
 assert.equal(network,0)
 console.log('PASS offline phone follow-up and zero external requests')
 console.log('PASS six offline clips, mobile, correction, callback, cancellation and reset')
}finally{await browser.close()}
})()
