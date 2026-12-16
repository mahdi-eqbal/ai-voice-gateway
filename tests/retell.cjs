const {chromium}=require('playwright'),fs=require('fs'),assert=require('node:assert')
;(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--autoplay-policy=no-user-gesture-required','--use-fake-device-for-media-stream','--allow-loopback-in-peer-connection']})
 try {
 const p=await b.newPage({permissions:['microphone']})
 await p.route('**/*',r=>r.request().url()==='http://127.0.0.1:8765/sdk-test'?r.fulfill({contentType:'text/html',body:'<body></body>'}):r.abort())
 await p.goto('http://127.0.0.1:8765/sdk-test')
 await p.addScriptTag({path:'runtime/node_modules/eventemitter3/dist/eventemitter3.umd.js'})
 await p.evaluate(()=>window.eventemitter3=window.EventEmitter3)
 await p.addScriptTag({path:'runtime/node_modules/retell-client-js-sdk/dist/index.umd.js'})
 const metrics=await p.evaluate(async input=>{
  const Real=RTCPeerConnection,remote=new Real({iceServers:[]}),ctx=new AudioContext()
  let local
  window.RTCPeerConnection=class extends Real{constructor(){super({iceServers:[]});local=this}}
  const audio=await ctx.decodeAudioData(Uint8Array.from(atob(input),c=>c.charCodeAt(0)).buffer)
  await ctx.resume()
  function source(){
   const dest=ctx.createMediaStreamDestination(),s=ctx.createBufferSource()
   s.buffer=audio;s.loop=true;s.connect(dest);s.start()
   return dest.stream
  }
  const mic=source(),answer=source()
  navigator.mediaDevices.getUserMedia=async()=>mic
  remote.ontrack=e=>{const a=document.createElement('audio');a.srcObject=new MediaStream([e.track]);a.autoplay=true;document.body.appendChild(a)}
  remote.addTrack(answer.getAudioTracks()[0],answer)
  const sleep=ms=>new Promise(r=>setTimeout(r,ms))
  async function description(pc){
   for(let i=0;i<50 && pc.iceGatheringState!=='complete';i++)await sleep(50)
   const lines=pc.localDescription.sdp.split('\r\n')
   const hosts=lines.filter(x=>x.startsWith('a=candidate:')&&x.split(' ')[4]==='127.0.0.1')
   if(!hosts.length)throw Error('no loopback candidate')
   return lines.filter(x=>!x.startsWith('a=candidate:')||hosts.includes(x)).join('\r\n')
  }
  window.fetch=async (url,init)=>{
   if(url.endsWith('/v1/webrtc/sessions')&&init.method==='POST'){
    await remote.setRemoteDescription({type:'offer',sdp:await description(local)})
    await remote.setLocalDescription(await remote.createAnswer())
    return Response.json({session_id:'fixture',sdp:await description(remote)})
   }
   return new Response(null,{status:204})
  }
  const client=new retellClientJsSdk.RetellWebClient(),events=[]
  for(const name of ['call_started','call_ready','call_ended','error'])client.on(name,()=>events.push(name))
  await client.startCall({callId:'fixture',accessToken:'fixture',transport:'gateway'})
  await sleep(2500)
  async function energy(pc){
   return [...(await pc.getStats()).values()].find(x=>x.type==='inbound-rtp')?.totalAudioEnergy||0
  }
  const result={mode:'Retell SDK 3.0.5 LOCAL_LIVE WebRTC with FIXTURE signaling, synthetic audio',events,connected:local.connectionState,inbound:await energy(remote),outbound:await energy(local)}
  client.stopCall();remote.close();await ctx.close()
  result.mic=mic.getTracks()[0].readyState
  return result
 },fs.readFileSync('runtime/dialog1.wav').toString('base64'))
 console.log(metrics)
 assert(metrics.connected==='connected'&&metrics.inbound>0&&metrics.outbound>0&&metrics.mic==='ended')
 assert.deepEqual(metrics.events,['call_started','call_ready','call_ended'])
 fs.writeFileSync('evidence/retell-sdk.json',JSON.stringify(metrics,null,2))
 }finally{await b.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})
