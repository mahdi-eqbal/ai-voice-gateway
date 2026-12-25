function speechGate(){
 let loud=0,gap=0,heard=false
 return data=>{
   let power=0
   for(const x of data)power+=x*x
   if(power>data.length*.012**2){
     loud+=data.length
     gap=0
     if(loud>=1280)heard=true
   }else{
     gap+=data.length
     if(!heard&&gap>960)loud=0
   }
   return {heard,done:heard&&gap>=12000}
 }
}
function spokenUnits(text){
 const match=/^(?:change quantity to )?(one|two|fifteen|fifty|1|2|15|50) each[.!]?$/.exec(text.trim().toLowerCase())
 return match?({one:1,two:2,fifteen:15,fifty:50}[match[1]]||Number(match[1])):null
}
function startVoice(){
 const Local=window.SpeechRecognition
 let offline=false,recognizer
 async function checkLocal(){
   try{
     if(!Local?.available||!('processLocally' in Local.prototype))return
     offline=await Local.available({langs:['en-US'],processLocally:true})==='available'
   }catch{}
 }
 checkLocal()
 function localQuantity(){
   quiet()
   slots={}
   phase='collect'
   let result=null
   try{
     const rec=recognizer=new Local()
     rec.lang='en-US'
     rec.processLocally=true
     if(rec.processLocally!==true)throw Error()
     rec.onresult=e=>{
       result=e.results.length===1&&e.results[0].isFinal?spokenUnits(e.results[0][0].transcript):null
     }
     rec.onerror=()=>{result=null;offline=false}
     rec.onend=()=>{
       if(!active||rec!==recognizer)return
       recognizer=null
       if(result){slots={quantity:result,unit:'each'};phase='product'}
       render('Quantity unclear. Enter it manually or try again.')
     }
     show('On-device speech','Listening…','Say “fifty each”, then pause.',selected)
     button('Discard turn',()=>{recognizer=null;rec.abort();render('How many units?')})
     rec.start()
   }catch{offline=false;recognizer=null;render('On-device speech unavailable.')}
 }
 let slots={},phase='collect',remaining=12,active=true,stop=null,automatic=false
 let replyUrl,turn=0,resumeTimer,selected='',guided=false
 function quiet(){
   clearTimeout(resumeTimer)
   stopSample()
   if(replyUrl)URL.revokeObjectURL(replyUrl)
   replyUrl=null
 }
 const close=()=>{
   active=false
   recognizer?.abort()
   stop?.(false)
   quiet()
   document.removeEventListener('visibilitychange',hide)
   window.removeEventListener('pagehide',exit)
 }
 function exit(){close();preview()}
 function hide(){if(document.hidden)exit()}
 document.addEventListener('visibilitychange',hide)
 window.addEventListener('pagehide',exit)
 function render(prompt){
   if(selected){
     const quantity=slots.quantity
     const valid=phase==='product'&&!slots.sku&&slots.unit==='each'&&[1,2,15,50].includes(quantity)
     show('Manual product · voice quantity',valid?'Check the quantity':prompt,
       valid?'Check both fields before requesting a read-back.':'Tap Speak and say only the quantity, for example “fifty each”.',
       selected+(valid?' × '+quantity+' each':' · quantity needed'))
     if(valid)button('Send for read-back',()=>{close();request('submit',0,{sku:selected,quantity})})
     if(remaining)button('Speak',()=>{turn=0;listen()})
     if(offline)button('Speak on device',localQuantity)
     button('Enter details manually',()=>{close();customise(selected)})
     button('Ask an operator',()=>{close();request('callback',0)})
     button('Exit voice demo',exit)
     return
   }
   const line=[slots.sku,slots.quantity&&slots.quantity+' each'].filter(Boolean).join(' × ')
   show('Local voice demo · '+remaining+' turns left',prompt,
     phase==='callback'?'Nothing has been sent. Ask the desk for help or restart with a fresh phrase.':
     guided?'Say “no” to restart. Check the model and quantity before sending.':
     'Use fictional details only. Speak one phrase per turn. Try “quote filter”, “filter fifteen”, “fifteen each”, then “change quantity to fifty each”.',
     line||'Awaiting details')
   if(phase==='review'){
     button('Send to desk for review',()=>{close();request('voice_review',0,{turn,sku:slots.sku,quantity:slots.quantity})})
   }else if(remaining&&phase!=='callback'&&phase!=='cancelled'){
     if(phase==='collect')button('Guided voice conversation',()=>{
       guided=true
       automatic=true
       phase='model'
       listen()
     })
     button('Speak',listen)
     if(!automatic)button('Hands-free conversation',()=>{automatic=true;listen()})
     else button('Pause conversation',()=>{automatic=false;quiet();render('Ready when you are.')})
   }
   if(['collect','product','callback','retry'].includes(phase)){
     if(remaining)button('Choose product and speak quantity',()=>{
       automatic=false;quiet()
       show('Manual product','Which product do you need?','Choose only an exact match. For other products, ask an operator.','No product selected')
       for(const [code,name] of [['F15','Filter 15'],['F50','Filter 50'],['V20','Valve 20']]){
         button(name,()=>{selected=code;slots={};phase='collect';turn=0;render('How many units?')})
       }
       button('Ask an operator',()=>{close();request('callback',0)})
       button('Exit voice demo',exit)
     })
     button('Enter details manually',()=>{close();customise()})
   }
   if(phase!=='cancelled')button('Ask an operator',()=>{close();request('callback',0)})
   if(phase==='callback'&&remaining)button('Restart voice demo',()=>{
     guided=false;automatic=false;quiet();turn=0;slots={};phase='collect';render('What would you like a quote for?')
   })
   button('Exit voice demo',exit)
 }
 async function analyse(samples){
   show('Processing','Checking your phrase…','Audio is processed locally in memory.')
   button('Exit voice demo',exit)
   try{
     const params=new URLSearchParams({turn})
     if(guided)params.set('guided','1')
     if(selected)params.set('units','1')
     const response=await fetch('./guest/voice?'+params,{method:'POST',headers:{'X-Demo-Token':token},body:wav(samples)})
     if(!active)return
     if(response.status===403||response.status===409){close();return request()}
     if(response.status===429){remaining=0;return render('Voice limit reached.')}
     if(!response.ok)throw Error()
     const data=await response.json()
     if(!active)return
     slots=data.slots
     turn=data.turn
     phase=data.phase
     remaining=data.remaining
     if(selected){
       if([1,2,15,50].includes(data.hint)){
         show('Voice suggestion','Did you mean '+data.hint+' each?',
           'Check the number carefully. Choose the correct quantity before sending.',selected+' · quantity needed')
         button('Use '+data.hint+' each',()=>{
           slots={quantity:data.hint,unit:'each'}
           phase='product'
           render('Check the quantity')
         })
         button('Enter details manually',()=>{close();customise(selected)})
         if(remaining)button('Try again',()=>render('How many units?'))
         button('Ask an operator',()=>{close();request('callback',0)})
         button('Exit voice demo',exit)
         return
       }
       if(phase==='cancelled'){selected='';render(data.prompt);return}
       render('Quantity not verified. Try again or enter the details manually.')
       return
     }
     render(data.prompt)
     const resume=()=>resumeTimer=setTimeout(()=>{
       if(active&&automatic&&remaining&&!document.hidden&&!['review','cancelled','callback','retry'].includes(phase))listen()
     },450)
     const fallback=()=>{
       if(!active||turn!==data.turn)return
       if(!data.audio){automatic=false;return}
       const bytes=Uint8Array.from(atob(data.audio),c=>c.charCodeAt(0))
       replyUrl=URL.createObjectURL(new Blob([bytes],{type:'audio/wav'}))
       playback.src=replyUrl
       playback.onended=resume
       playback.play().catch(()=>{automatic=false})
     }
     const voice=window.speechSynthesis?.getVoices().find(v=>v.localService&&v.lang.startsWith('en'))
     if(voice){
       speech=new SpeechSynthesisUtterance(data.prompt)
       speech.voice=voice
       speech.lang=voice.lang
       speech.rate=.95
       speech.onend=resume
       speech.onerror=e=>{if(!['canceled','interrupted'].includes(e.error))fallback()}
       window.speechSynthesis.speak(speech)
     }else fallback()
   }catch{if(active)render('Audio unavailable. Please try again or ask the desk.')}
 }
 async function listen(){
   if(stop||!active)return
   if(speech){speech.onend=null;speech.onerror=null}
   quiet()
   show('Microphone','Allow microphone access for this turn','Recording stops after a pause or eight seconds.')
   button('Exit voice demo',exit)
   let stream,ctx,timer,finished=false
   const samples=[]
   function release(){
     clearTimeout(timer)
     stream?.getTracks().forEach(track=>track.stop())
     ctx?.close()
   }
   try{
     stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true,channelCount:1}})
     if(!active)return release()
     ctx=new AudioContext({sampleRate:16000})
     await ctx.audioWorklet.addModule('./capture.js')
     if(!active)return release()
     const node=new AudioWorkletNode(ctx,'voice-capture')
     let heard=false
     const detect=speechGate()
     stop=send=>{
       if(finished)return
       finished=true
       stop=null
       node.port.onmessage=null
       release()
       if(!active)return
       if(send&&heard&&samples.length>=3200)analyse(samples.slice(0,128000))
       else {automatic=false;render('Ready for another turn.')}
     }
     show('Microphone on','Listening…','Pause to finish your turn.')
     button('Finish turn',()=>stop(true))
     button('Discard turn',()=>stop(false))
     node.port.onmessage=({data})=>{
       samples.push(...data)
       const state=detect(data)
       heard=state.heard
       if(state.done||samples.length>=128000)stop(true)
     }
     timer=setTimeout(()=>stop(true),8000)
     ctx.createMediaStreamSource(stream).connect(node)
     node.connect(ctx.destination)
     await ctx.resume()
   }catch{
     release()
     if(active&&!finished)render('Check microphone access or use the sample enquiry.')
   }
 }
 window.speechSynthesis?.getVoices()
 render('What would you like a quote for?')
}
