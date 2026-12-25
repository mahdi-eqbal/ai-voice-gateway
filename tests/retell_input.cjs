const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),assert=require('node:assert')
;(async()=>{
 const review=process.argv.includes('--review')
 const file=path.resolve(review?'runtime/rfq-review.wav':'runtime/rfq-synthetic.wav')
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-background-networking','--use-fake-device-for-media-stream','--use-file-for-fake-audio-capture='+file+'%noloop']})
 try {
 const p=await b.newPage({permissions:['microphone']})
 await p.route('**/*',r=>r.request().url()==='http://127.0.0.1:8765/input-test'?r.fulfill({contentType:'text/html',body:'<body></body>'}):r.abort())
 await p.goto('http://127.0.0.1:8765/input-test')
 const defaults=process.argv.includes('--defaults')
 const result=await p.evaluate(async ({defaults,review})=>{
 const stream=await navigator.mediaDevices.getUserMedia({audio:defaults?true:{autoGainControl:false,noiseSuppression:false,echoCancellation:false}})
 const track=stream.getAudioTracks()[0]
 const ctx=new AudioContext(),a=ctx.createAnalyser()
 ctx.createMediaStreamSource(stream).connect(a)
 await ctx.resume()
 const data=new Float32Array(a.fftSize),peaks=[]
 const t=performance.now()
 while(performance.now()-t<(review?56000:39000)){
   a.getFloatTimeDomainData(data)
   const i=Math.floor((performance.now()-t)/1000)
   peaks[i]=Math.max(peaks[i]||0,...data.map(Math.abs))
   await new Promise(r=>setTimeout(r,25))
 }
 track.stop();await ctx.close()
 return {activeSeconds:peaks.flatMap((v,i)=>v>.01?[i]:[]),ended:track.readyState==='ended'}
 },{defaults,review})
 console.log(result)
 const starts=review?[4,14,23,33,48]:[4,14,23,33]
 assert(starts.every((t,n)=>result.activeSeconds.some(i=>i>=t&&i<t+(review&&n===4?7:3))))
 assert(result.ended && result.activeSeconds.every(i=>starts.some((t,n)=>i>=t-1&&i<=t+(review&&n===4?7:4))))
 const suffix=review?'-review':''
 fs.writeFileSync(`evidence/retell-input${defaults?'-default':''}${suffix}.json`,JSON.stringify({mode:'LOCAL_LIVE Chrome synthetic microphone only',...result,sha256:require('crypto').createHash('sha256').update(fs.readFileSync(file)).digest('hex')},null,2))
 }finally{await b.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})
