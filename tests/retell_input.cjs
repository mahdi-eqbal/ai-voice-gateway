const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),assert=require('node:assert')
;(async()=>{
 const file=path.resolve('runtime/rfq-synthetic.wav')
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--use-fake-device-for-media-stream','--use-file-for-fake-audio-capture='+file+'%noloop']})
 try {
 const p=await b.newPage({permissions:['microphone']})
 await p.route('**/*',r=>r.request().url()==='http://127.0.0.1:8765/input-test'?r.fulfill({contentType:'text/html',body:'<body></body>'}):r.abort())
 await p.goto('http://127.0.0.1:8765/input-test')
 const defaults=process.argv.includes('--defaults')
 const result=await p.evaluate(async defaults=>{
 const stream=await navigator.mediaDevices.getUserMedia({audio:defaults?true:{autoGainControl:false,noiseSuppression:false,echoCancellation:false}})
 const track=stream.getAudioTracks()[0]
 const ctx=new AudioContext(),a=ctx.createAnalyser()
 ctx.createMediaStreamSource(stream).connect(a)
 await ctx.resume()
 const data=new Float32Array(a.fftSize),peaks=[]
 const t=performance.now()
 while(performance.now()-t<39000){
   a.getFloatTimeDomainData(data)
   const i=Math.floor((performance.now()-t)/1000)
   peaks[i]=Math.max(peaks[i]||0,...data.map(Math.abs))
   await new Promise(r=>setTimeout(r,25))
 }
 track.stop();await ctx.close()
 return {activeSeconds:peaks.flatMap((v,i)=>v>.01?[i]:[]),ended:track.readyState==='ended'}
 },defaults)
 console.log(result)
 const starts=[4,14,23,33]
 assert(result.ended && starts.every(t=>result.activeSeconds.some(i=>i>=t&&i<t+3)))
 assert(result.activeSeconds.every(i=>starts.some(t=>i>=t-1&&i<=t+4)))
 fs.writeFileSync(defaults?'evidence/retell-input-default.json':'evidence/retell-input.json',JSON.stringify({mode:'LOCAL_LIVE Chrome synthetic microphone only',...result,sha256:require('crypto').createHash('sha256').update(fs.readFileSync(file)).digest('hex')},null,2))
 }finally{await b.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})
