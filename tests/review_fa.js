el('build').value=version
const methods=['manual','assisted']
function refreshFa(){
 const r=record(),t=r.timing
 const total=Object.values(r.cases).filter(v=>v==='pass').length
 const labels={'HOLD':'نیازمند بررسی','INCOMPLETE':'ناقص','REHEARSAL ONLY':'فقط تمرین داخلی','AWAITING SIGN-OFF':'در انتظار تأیید مستقل'}
 el('status').textContent=total+' از ۱۰ مطابق انتظار · '+labels[r.outcome]
 const pairs=t.rows.filter(row=>methods.every(m=>row[m]!==null&&row[m+'Error']!==null)).length
 el('timing').textContent=pairs+' از ۳ جفت کامل'+(t.savingPercent===null?'':' · کاهش زمان '+t.savingPercent.toFixed(1)+'٪')
 for(const id of ['draft','restore','reset','print'])el(id).disabled=!!running
 for(const b of document.querySelectorAll('.start'))b.disabled=!!running&&running.start!==b
 if(running){
   el('timing').textContent='برای ثبت زمان، پایان را بزنید.'
   el('status').textContent='زمان‌سنج باز است.'
 }
}
function timers(){
 for(const [i,item] of [...el('pairs').children].entries()){
  for(const m of methods){
   const field=el(m+i),start=document.createElement('button'),end=document.createElement('button')
   start.className='start';start.textContent='شروع';end.textContent='پایان';end.disabled=true
   field.after(start,end)
   function tick(){field.value=Math.floor((running.ms+performance.now()-running.at)/1000)}
   function pause(){
    running.ms+=performance.now()-running.at
    clearInterval(running.interval);running.interval=null
    field.value=Math.floor(running.ms/1000);start.textContent='ادامه'
   }
   start.onclick=()=>{
    if(running&&running.start!==start)return
    if(!running){
     if(field.value&&!confirm('زمان قبلی این ردیف جایگزین شود؟'))return
     running={start,ms:0};field.readOnly=true;end.disabled=false
     el(m+'Error'+i).value=''
    }
    if(running.interval)pause()
    else{
     running.at=performance.now();running.interval=setInterval(tick,200)
     start.textContent='مکث';tick()
    }
    refreshFa()
   }
   end.onclick=()=>{
    if(running.interval)pause()
    if(running.ms<1000){alert('کمتر از یک ثانیه ثبت شده است. ادامه دهید.');return}
    field.value=Math.round(running.ms/1000);field.readOnly=false;start.textContent='شروع'
    running=null;end.disabled=true;refreshFa()
   }
   field.addEventListener('input',()=>{el(m+'Error'+i).value=''})
  }
 }
}
const clearOriginal=el('reset').onclick
el('reset').onclick=()=>{
 clearOriginal()
 if(!el('pairs').querySelector('.start')){timers();el('notice').textContent=''}
 refreshFa()
}
document.addEventListener('input',refreshFa)
document.addEventListener('change',refreshFa)
el('draft').onclick=()=>el('save').click()
let dirty=false
window.addEventListener('beforeunload',e=>{
 if(dirty||running){e.preventDefault();e.returnValue=true}
})
document.addEventListener('input',e=>{if(e.target!==el('restore'))dirty=true})
document.addEventListener('click',e=>{
 if(e.target.matches('#pairs button'))dirty=true
 if(e.target===el('save')){
   dirty=false
   el('notice').textContent='دانلود درخواست شد. قبل از بستن صفحه وجود فایل JSON را بررسی کنید.'
 }
})
el('restore').onchange=async()=>{
 const file=el('restore').files[0]
 if(!file)return
 el('restore').value=''
 try{
  if(file.size>32768)throw Error()
  const r=JSON.parse(await file.text())
  if(running||r.schema!==2||r.mode!=='FIXTURE'||r.build!==version||r.authorises_release!==false||
     !['rehearsal','independent'].includes(r.observer)||Object.keys(r.cases).length!==tests.length||
     !tests.every(([id])=>['pass','fail','blocked','pending'].includes(r.cases[id]))||
     !Array.isArray(r.timing.rows)||r.timing.rows.length!==3)throw Error()
  const rows=r.timing.rows
  rows.forEach((row,i)=>{
   if(row.name!==scenarios[i]||!methods.includes(row.first)||(i&&rows[i-1].first===row.first))throw Error()
   for(const m of methods)if(!(row[m]===null||Number.isInteger(row[m])&&row[m]>=1&&row[m]<=86400)||
      ![null,0,1].includes(row[m+'Error']))throw Error()
  })
  if(!confirm('اطلاعات فرم با مقادیر فایل جایگزین شود؟'))return
  el('role').value=r.observer
  for(const [id] of tests)el(id).value=r.cases[id]
  rows.forEach((row,i)=>{
   const item=el('pairs').children[i]
   item.dataset.first=row.first
   item.querySelector('strong').textContent=item.querySelector('strong').textContent.split(' · ')[0]+' · ابتدا '+(row.first==='manual'?'دستی':'با دستیار')
   for(const m of methods){el(m+i).value=row[m]??'';el(m+'Error'+i).value=row[m+'Error']??''}
  })
  el('notice').textContent='اطلاعات بازیابی و نتیجه دوباره محاسبه شد.'
  dirty=false
  refreshFa()
 }catch{el('notice').textContent='فایل معتبر نیست یا برای نسخهٔ دیگری است. فرم تغییر نکرد.'}
}
timers()
refreshFa()
