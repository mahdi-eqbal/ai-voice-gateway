const {chromium}=require('playwright')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']})
 try{
 const p=await b.newPage({viewport:{width:390,height:810}})
 p.on('pageerror',e=>console.log(e.message))
 p.on('console',m=>console.log(m.text().slice(0,100)))
 p.on('websocket',w=>w.on('framereceived',f=>console.log('received',f.payload.length)))
 await p.goto('http://127.0.0.1:8771/')
 async function check(txt){
 await p.waitForFunction(t=>document.querySelector('#status').textContent.includes(t),txt,{timeout:14000}).catch(async e=>{throw Error(await p.locator('#status').innerText())})
 }
 if(await p.isEnabled('#live'))throw Error('consent')
 await p.click('#echo');await check('آزمون محلی تمام')
 await p.check('#consent');await p.click('#live');await check('فعال نشده')
 await p.click('#echo');await check('الان');await p.click('#stop');await check('متوقف')
 console.log('PASS echo, locked live, stop')
 }finally{await b.close()}
})()
