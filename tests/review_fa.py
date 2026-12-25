"""Produce the offline Persian companion using the canonical decision logic."""
from pathlib import Path
import json, re
root=Path(__file__).resolve().parents[1]
build=json.loads((root/'evidence/local-build.json').read_text())['build']
s=(root/'docs/Acceptance.html').read_text(encoding='utf8')
s=s.replace('lang="en"','lang="fa" dir="rtl"').replace('Acceptance workbook','ارزیابی اپراتور')
s=s.replace('</style>','body{font-family:Tahoma,sans-serif;line-height:1.9}h1{font: bold 26px/1.6 Tahoma}button{margin:4px}input{direction:ltr}article select{margin:0}#build{width:100%}small{display:block;color:#36685d}</style>')
s=s[:s.index('<header>')]+'''<header><bdi>FENMERE / FIXTURE</bdi><h1>ارزیابی میز استعلام</h1>این صفحه فقط نتیجه را ثبت می‌کند. نمونه را در پنجرهٔ دیگر اجرا کنید. از اطلاعات ساختگی استفاده کنید.</header>
<section><h2>۱. شروع یا ادامه</h2>
<label>نسخهٔ پروژه <input id="build" readonly></label>
<label>نوع بررسی <select id="role"><option value="rehearsal">تمرین داخلی</option><option value="independent">مشاهده توسط ارزیاب مستقل</option></select></label>
<p>برای ادامه، فایل JSON ذخیره‌شدهٔ همین نسخه را انتخاب کنید. قبل از بستن صفحه، نتیجه را ذخیره کنید.</p>
<label>بازیابی فایل <input id="restore" type="file" accept=".json"></label>
<button id="draft">ذخیرهٔ پیشرفت</button><output id="notice" role="status"></output></section>
<section><h2>۲. بررسی عملکرد</h2><p>فقط مواردی را که دیده‌اید علامت بزنید. گزینهٔ «مانع اجرا» برای مواردی است که نتوانسته‌اید آزمایش کنید.</p><div id="cases"></div></section>
<section><h2>۳. زمان کار اپراتور</h2><p>هر درخواست را به ترتیب نوشته‌شده یک بار دستی و یک بار با دستیار اجرا کنید. اصلاحات را حساب کنید. برای انتظار بدون کار مکث بزنید. زمان تخمینی وارد نکنید. تأیید کالای اشتباه یا تعداد اشتباه خطای بحرانی است.</p>
<div id="pairs"></div><output id="timing" aria-live="polite"></output>
<p>هدف تمرینی، کاهش دست‌کم ۲۵ درصدی مجموع زمان و نبود خطای بحرانی در روش دستیار است.</p></section>
<section><h2>۴. نتیجه</h2><output id="status" aria-live="polite"></output><p>این فرم اجازهٔ انتشار یا ثبت سفارش نمی‌دهد.</p>
<button id="save">ذخیرهٔ نتیجه</button><button id="print">چاپ</button><button id="reset">پاک کردن فرم</button></section>
<script>
const tests=[
['RFQ','اصلاح تعداد','مدل F15 را ثابت نگه دارید. تعداد را از ۱۵ به ۵۰ تغییر دهید. فقط نسخهٔ جدید باید قابل تأیید باشد.'],
['HOLD','کالای ناشناخته','نمونهٔ صوتی خارج کاتالوگ باید بدون تأیید کالا به اپراتور ارجاع شود.'],
['EDIT','تأیید قدیمی','در صف، Correct را بزنید. کالا و تعداد را انتخاب کنید و پس از Preview line، گزینهٔ Save for read-back را بزنید. تأیید صفحهٔ قدیمی مهمان باید رد شود. بعد از تازه‌سازی، خط جدید را بررسی کنید.'],
['CANCEL','لغو','درخواست را لغو کنید. امکان بازگشایی و یادآوری فعال باید حذف شود و سابقه باقی بماند.'],
['ACCESS','دسترسی مهمان','یک دعوت را باطل کنید. پس از تازه‌سازی فقط همان لینک باید از کار بیفتد.'],
['TASK','واگذاری','پیگیری ۱۵ دقیقه‌ای به Technical بدهید. موعد و سابقه را در صف بررسی کنید.'],
['CASE','رسید','رسید ذخیره‌شده را تطبیق دهید. یک ورودی HOLD با صفر سفارش و صفر ارسال انتظار می‌رود.'],
['REPORT','گزارش','خروجی CSV داشبورد باید فقط تجمیعی باشد و برآورد پوندی را جدا نشان دهد.'],
['RESET','خروج','کلید آزمایشگاه را از صفحه پاک کنید. نتایج، پخش، لینک مهمان و دسترسی دانلود باید پاک یا غیرفعال شوند.'],
['FALLBACK','نمایش آفلاین','در PDF آفلاین، تاریخ نتایج، نمونهٔ لغوشده و فرض‌های هزینه را پیدا کنید.']]
'''+s[s.index('const el='):]
for a,b in [('Not observed','مشاهده نشده'),('Observed as expected','مطابق انتظار'),('Failed','ناموفق'),('Blocked','مانع اجرا'),('Error review pending','خطا بررسی نشده'),('No critical error','بدون خطای بحرانی'),('Critical error','خطای بحرانی'),('Seconds','ثانیه'),('Clear all observations?','همهٔ موارد پاک شوند؟')]:
    s=s.replace(a,b)
s=s.replace("heading.textContent=name+' · '+item.dataset.first+' first'","heading.textContent=['درخواست روشن برای ۱۵ عدد F15','اصلاح تعداد از ۱۵ به ۵۰','ارجاع کالای ناشناخته'][i]+' · ابتدا '+(item.dataset.first==='manual'?'دستی':'با دستیار')")
s=s.replace("label.append(method+' ',time)","label.append(method==='manual'?'دستی ':'با دستیار ',time)")
s=s.replace("el('build').value=''","el('build').value=version")
s=s.replace("el('save').disabled=!","el('save').disabled=running!==null||!")
s=s.replace('const tests=[',f"const version='{build}'\nlet running=null\nconst tests=[")
s=s.replace('record()\n</script>',(root/'tests/review_fa.js').read_text(encoding='utf8')+'\n</script>')
(root/'docs/Acceptance-FA.html').write_text(s,encoding='utf8')
