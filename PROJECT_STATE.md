## Fenmere v1.0 Demo | ۲۰۲۶-۱۲-۲۵
کار اجرایی نمونه برای ارائه خصوصی بسته شد. ویدئو بنا به تصمیم مالک خارج از تحویل است. مستندات نسخه در docs/FINAL_FA.md و راهنمای جلسه در docs/Presenter.pdf قرار دارند. وضعیت‌های قدیمی‌تر سابقه هستند.
ادامه از ساخت دعوت تازه در زمان جلسه برای گیرنده مجاز.

## ۲۰۲۶-۱۲-۲۵ | بازیابی و اجرای پس از ری‌استارت مالک
هدف و وضعیت آغازین کار، آماده‌سازی نسخه قابل بازیابی و بررسی Start-Fenmere.ps1 پس از راه‌اندازی ویندوز بود.
نسخه خصوصی Fenmere-271e58b6b590.zip با ۶۶۸۸ فایل و SHA256 مطابق، بدون بانک قبلی و اسرار، در مسیر جدا بازیابی شد. آزمون بانک ساختگی، جداسازی و ابطال مهمان و بازتولید بسته آفلاین موفق بود. شواهد در runtime/restore-final.log و راهنما در docs/RECOVERY_SHOW_FA.md. فقط Customer-Preview.zip برای مشتری است.
پس از ری‌استارت توسط مالک، اجرای دستی اسکریپت اصلی بدون ورود دوباره توکن موفق بود. میز ۸۷۶۵ پاسخ ۲۰۰، مبدأ ۸۷۷۳ ناشناس ۴۰۳، تونل ۲۰۲۴۱ چهار اتصال آماده و مسیر /fenmere/ پاسخ ۳۰۲ به Cloudflare Access داشت. اجرای خودکار در ورود ویندوز و بازیابی روی دستگاه دیگر آزموده نشد. تأیید صوتی و لغو مهمان قبلاً انجام شد. هشدارهای قبلی دو وابستگی همچنان تحت کنترل و پیگیری هستند.
ادامه از آماده‌سازی دعوت تازه فقط در زمان ارائه و با تعیین گیرنده. برای اجرای بعدی Start-Fenmere.cmd کافی است.

## نتیجه نهایی آزمون صوتی موبایل روی دامنه خصوصی
مالک نمایش Revision 5 را روی موبایل تأیید کرد. ad6eb44059، هفت نوبت، F15 × 50 each، صف اپراتور، اصلاح ساختاری نسخه ۲، تأیید موبایل ۳، بررسی ۴ و approved_fixture نسخه ۵ با رسید local. ارسال دستی و بازبینی آزمایشی. آزمون موفق را تکرار نکن. Access و DNS و تونل خصوصی قبلاً برقرار شدند. بعدی بررسی راه‌اندازی پس از ریست، وضعیت انقضای دعوت و دسترسی مهمان مجزا، هشدارهای وابستگی و بسته ارائه. دسترسی همچنان مختص مالک. تلفن بسته است.

## fenmere-d15d3efcb501247d | کتابخانهٔ خصوصی دموها
ریشهٔ demo.gtmflow.co.uk برای فهرست پروژه‌ها و /fenmere/ برای Fenmere است. مرحلهٔ تلفن نمونهٔ تجاری کامل انجام شد. پیش‌نمایش محلی http://127.0.0.1:8772/ و میز اپراتور http://127.0.0.1:8765/ است. آزمون مرورگر موبایل، دعوت، اصلاح، تأیید، لغو، خروج و ابطال موفق بود. کنترل Access با کلید موقت محلی، جداسازی مسیرها و دریافت فایل‌های واقعی از Gateway محلی موفق بود. آزمون فایل‌ها با FENMERE_CHECK_LOCAL_ASSETS=1 فعال می‌شود. شش هشدار وابستگی پایه به قوت خود باقی‌اند.
ادامه از آماده‌سازی Access واقعی فقط پس از مجوز مالک. DNS و انتشار انجام نشده‌اند. تکرار آزمون تلفن در برنامه نیست.

## ۲۰۲۶-۱۲-۲۱ | تلفن نمونهٔ تجاری Fenmere — کامل انجام شد
مالک پروژه این مرحله را بر پایهٔ مجموعهٔ شواهد پذیرفت و بست. تماس واقعی خروجی Twilio به Fanytel برقرار شد و کاربر دریافت تماس را تأیید کرد. آزمون‌های مکالمهٔ موبایل و آزمون جداگانهٔ انتقال درخواست F15 با تعداد ۵۰ از Gateway به P02 آزمایشی، شواهد تکمیلی این مرحله‌اند. رسید evidence/twilio-local-p02.json وضعیت HOLD، صفر سفارش و صفر پیام خروجی را نشان می‌دهد.
این تصمیم جایگزین اولویت‌های قبلی تلفن است. تکرار تماس، پیگیری امضای Trial یا خرید شماره در برنامهٔ جاری نیست.
ادامه از پورتال خصوصی demo.gtmflow.co.uk با بررسی محلی دسترسی مهمان و جداسازی پنل مدیریت. تغییر DNS و انتشار فقط با مجوز صریح مالک.

---

## Twilio Trial | 2026-12-21 | fenmere-d726be6e5496e789
تماس خروجی مجاز انجام شد. موجودی پنل از ۷۳ به ۷۲ دقیقه رسید. تونل HTTP/2 فعال بود. گیرنده Webhook received و Signature header absent ثبت کرد. امضایی به برنامه نرسید. محل حذف یا عدم ارسال نامشخص است. احراز هویت حفظ شد. ادامه از تست مستقل عبور هدر آزمایشی در تونل بدون تماس و بدون استفاده از کلید واقعی. بدون مجوز جدید تماس نگیرید.
## fenmere-d726be6e5496e789 | پس از ریست
پایگاه داده، Gateway FIXTURE و پورتال محلی بازیابی شدند. آزمون HTTP امضاشده پنج مرحله تا P02 HOLD با استفاده مجدد از رسید قبلی، بدون سفارش و خروجی موفق شد. ۱۱ آزمون امضا و تفکیک خطا موفق. شش هشدار قدیمی وابستگی باقی است. تونل و تماس جدید اجرا نشد. علت دقیق هدر در تماس قبلی قابل بازیابی نیست.
ادامه از بررسی گزارش درخواست قبلی در Twilio در صورت دسترسی، سپس فقط با اجازه کاربر یک تماس رایگان با تونل جدید و تشخیص دقیق هدر. امضا الزامی است.
## Twilio Trial | fenmere-5009e86ec3e2dbf5 | نتیجه تماس مجدد
راه‌اندازی نسخه جدید پس از بستن پنجره قبلی موفق شد. تماس مجاز 23:00:38 در Trial با 74 دقیقه پیش از تماس ثبت شد. گیرنده Webhook received سپس Missing or ambiguous signature headers پیش از بررسی محتوا داد. امضا غایب، خالی یا چندگانه یا تنظیمات امضا تکراری بوده است. علت در سمت فرستنده یا مسیر مشخص نیست. اعتبارسنجی حفظ شد. ادامه از بررسی پشتیبانی امضای Custom TwiML در Trial بدون انتقال داده یا تماس مجدد بدون اجازه. توکن ذخیره نشده.
## fenmere-5009e86ec3e2dbf5 | Twilio Trial
تماس خروجی اول زنگ خورد و گیرنده Signature rejected داد. علت قطعی مشخص نیست. اصلاح FormData و تفکیک خطاهای امضا، ۶ آزمون tests/twilio_signature.py موفق. راه‌اندازی مجدد خودکار مسدود شد. ادامه از بستن گیرنده قدیمی، اجرای runtime/outbound-session.ps1 و ورود محلی توکن، سپس فقط یک تماس مجدد رایگان به Fanytel تأییدشده با URL جدید. تأیید زنده باقی است.
## fenmere-6019641edadb1f01 | Twilio outbound
تماس ورودی Fanytel قطع شد. کاربر فقط یک تماس معکوس رایگان به Fanytel تأییدشده خواسته. runtime/outbound-session.ps1 و twilio_trial.py --outbound فعال شد. تست HTTP امضاشده ۵ مرحله و رد جهت غلط، P02 HOLD قبلی بدون تکرار موفق. ادامه از ورود محلی اطلاعات، Start a call / Custom با نشانی جدید و بررسی Trial قبل از تماس. تماس واقعی هنوز برقرار نشده.
## fenmere-93fe734ce527f57c | Twilio Trial
تماس کاربر قطع شد. Logs آزمایشی خالی و POST با ساختار صحیح، بدون رسید واقعی. علت قطع نامعلوم. tests/twilio_http.py پنج مرحله HTTP امضاشده محلی و درخواست تکراری را تا رسید قبلی P02 در HOLD با صفر سفارش و خروجی تأیید کرد. برخورد نام فایل رسید تکراری ویندوز رفع شد. این آزمون تلفن واقعی نیست. ادامه از بررسی شناسه تماس‌گیرنده و گزارش اپراتور، بدون تکرار خودکار تماس. URL موقت قبلی را مجدد استفاده نکنید.
## Twilio Trial | fenmere-d2113988787154ef
اولویت فعلی فقط تماس ورودی آزمایشی بدون Upgrade و بدون Retell است. نسخه ۹۷ فایل دارد. در tests/twilio_local.py امضا، ترتیب، لغو، تماس‌گیرنده و تکرار بررسی شد. خطای اجرای مجدد وظیفه پس‌زمینه با ذخیره فقط XML رفع شد. انتقال محلی جداگانه همان نمونه F15 × 50 با نقش‌های ساختگی تا P02 موفق بود. evidence/twilio-local-p02.json یک intake در hold، صفر سفارش و صفر خروجی را نشان می‌دهد. این آزمون شامل گفتار واقعی نبود. شش هشدار قبلی وابستگی پایه باقی است. SDK twilio 9.14.1 در runtime/twilio-deps است.
ادامه از اخذ اجازه صریح برای تونل موقت عمومی فقط به 127.0.0.1:8774 با runtime/cloudflared.exe و بدون DNS. هنوز تونل، تماس و ذخیره تنظیمات انجام نشده. ابتدا سلامت Gateway آزمایشی و آزاد بودن پورت بررسی شود. Twilio-Trial.cmd را در پنجره کاربر اجرا کنید. نشانی پایه HTTPS تونل بدون اسلش آخر، شماره تأییدشده و شماره آزمایشی با کد کشور و Auth Token فقط محلی وارد شوند. URL تولیدشده با POST در Receive a call / Custom برای یک تماس تا ۱۵ دقیقه. متن به ترتیب Filter fifteen / Fifteen each / Change quantity to fifty each / Yes please send it for operator review. پس از بررسی evidence/twilio-trial-p02.json تنظیم پیشین بازگردد و تونل و گیرنده بسته شوند. در صورت رسید معلق runtime/twilio-trial.ticket ابتدا تطبیق دهید و تماس را تکرار نکنید.

# Fenmere | وضعیت جاری مشترک بین حساب‌ها
## آماده‌سازی خصوصی تلفن و دامنه | fenmere-e8019e4a992fe539
بررسی قیمت و مدارک و آزمون‌های آفلاین انجام شدند. راهنما docs/PRIVATE_SETUP_FA.md و محاسبه‌گر docs/Phone-Cost.ps1 است. موبایل بریتانیا گزینه پیشنهادی مشروط به نوع متقاضی است. خرید و احراز هویت حساب، تنظیمات واقعی و اتصال انجام نشده‌اند. نسخه جاری ۹۵ فایل دارد. بسته آزمون پایه runtime/check-fenmere-e8019e4a992fe539.zip با ۷۰ فایل تطبیق داده شد. آزمون‌های جدید خصوصی جدا از این بسته‌اند.

راه‌اندازی از خاموشی هر سه سرویس محلی با docs/Present.cmd تأیید شد. اجرای مجدد همان فرایندها را حفظ کرد. پس از پیام Guest portal ready میز را باز کنید. پنجره‌ای را که پورتال را شروع کرده باز نگه دارید.
راهنمای جلسه docs/PRESENTATION_FA.md و راه‌انداز docs/Present.cmd آماده‌اند. بسته آفلاین اکنون سه مسیر شامل Missed transfer دارد. وضعیت اتصال تلفن و انتشار همچنان غیرفعال است.
بسته آفلاین نمایش خصوصی runtime/voice-preview.zip و صفحه runtime/voice-preview/Start.html است. شش کلیپ مصنوعی توکار، اصلاح تعداد، ارجاع، لغو و نمایش نتیجه تاریخی در مرورگر آفلاین تست شدند. تماس زنده یا سفارش ایجاد نمی‌شود. انتشار عمومی، هزینه، اتصال تلفن و تغییر DNS همچنان نیازمند مجوز جداگانه‌اند.
با تصمیم مالک، ارزیابی راحتی کار با ناظر انسانی، زمان‌سنجی واقعی اپراتور و دریافت نظر مشتری از دامنه و مراحل باقی‌مانده نمونه حذف شدند. این موارد را درخواست نکن. فرم‌های قبلی صرفاً آرشیوی هستند. در گزارش از ادعای تأیید انسانی یا صرفه‌جویی واقعی خودداری کن. بازبینی انسانی درخواست‌های مبهم در خود محصول همچنان الزامی است.
نسخه پیشین fenmere-aaa298ed8ed0465b است. پورتال محلی با صدای مصنوعی روی 8772 تا صف 8765 آزموده شد. Start-PhoneLab.ps1 به‌صورت پیش‌فرض تغییرات را برمی‌گرداند. راهنما در docs/GUEST_ACCESS.md است. بسته runtime/check-fenmere-aaa298ed8ed0465b.zip با ۷۰ فایل بررسی شد. گزارش شش موفقیت رایانه دوم فقط متعلق به fenmere-995526e2b10b581d است و تکرار لازم نیست. تلفن واقعی و دامنه غیرفعال‌اند.

محیط‌های جداگانه core-isolated و rtc-isolated روی همین ویندوز تأیید شدند. کمبود فراداده و خطای RTC مربوط به پوشه‌های قبلی است. راهنمای جاری در انتهای docs/DESK_OPERATIONS_FA.md است. هر دو قفل آفلاین با pip --require-hashes --no-index بررسی شدند. آزمون فیزیکی هنوز باز است.
هدف نمونهٔ تجاری استعلام صوتی HVAC طبق V2 است. گزارش فارسی و رابط انگلیسی. فقط FIXTURE محلی و داده مصنوعی. Gateway روی 127.0.0.1:8765 و PostgreSQL روی 55487 است. پس از خاموشی در صورت نیاز سلامت را بررسی کن. Start-Demo.ps1 برای راه‌اندازی محلی است.
هسته شامل مکالمه، اصلاح محصول و تعداد، لغو، ارجاع انسانی، پیام صوتی، صف، نقش‌ها، داشبورد، برآورد هزینه فرضی و سابقه تیم و مشتری آزمایشی است. اعتبارسنجی مستقل گفتار کامل نیست. رسیدهای قبلی P02 در HOLD آزمایشی هستند. شواهد در evidence/receipt-batch.json و evidence/desk-handoff.json است. سفارش واقعی و ERP خارج از محدوده‌اند.
ضمن حفظ کیفیت و سهمیه Plus فقط تغییرات و ریسک‌های مستقیم را بسنج. انتشار دمو روی demo.gtmflow.co.uk و تلفن واقعی برای آخر برنامه‌اند. بدون مجوز صریح هزینه، انتشار، تغییر DNS، پیام خارجی و اتصال واقعی ممنوع است. AGENTS.md، ROADMAP.md و docs/ADR.md را رعایت کن.
نقطهٔ ادامه در آخرین بخش docs/PROGRESS_LOG_FA.md است. مطالب پایین صفحه صرفاً سوابق قدیمی‌اند.
پیگیری desk شامل اعلان داخلی موعد ۱۵ دقیقه‌ای و دیرکرد، و دانلود CSV تجمیعی پس از Refresh dashboard است.
نمای یکپارچه رسید، راهنمای docs/DESK_OPERATIONS_FA.md، برگه docs/Fenmere-brief.pdf و کنترل محلی ./demo.ps1 -Readiness آماده‌اند. سرویس دائمی پیام صوتی نصب نشده است.
نسخه fenmere-432d34c281230574 برای ارزیابی محلی آماده است. وضعیت صوت مهمان سمت سرور به دعوت و نوبت متصل شد. لغو، ابطال دعوت و جلوگیری از ارسال پیش‌فرض آزموده شدند. رسید تماس زنده جدید نداریم. نتیجه تاریخی ۵۶ از ۶۰ مربوط به نسخه قبلی است. راهنمای ارزیابی مستقل در docs/PILOT.md است. شش وابستگی اصلی و ۱۴ وابستگی RTC در محیط جاری از روی فراداده تأیید نشدند.

نسخه آفلاین در runtime/preview-fenmere-995526e2b10b581d/Start.html است. گزارش runtime/offline-preflight.json موفقیت منطق مستقل و بارگذاری Gateway و صدا را نشان می‌دهد. بارگذاری RTC و VAD باز است. راهنمای اجرا در docs/DESK_OPERATIONS_FA.md است.
کاربرگ فارسی یکپارچه docs/Acceptance-FA.html شامل زمان‌سنج و بازیابی JSON آماده است. فرم فقط سابقه است.
<!-- ARCHIVE -->

# Handoff • 2026-12-16
Workspace C:/Users/BahaRayaneh/Documents/Codex/2026-12-16/the-product-direction-architecture-and-phased/outputs
Main branch. Core checkpoint d97110d. Read git log -1 and git status -sb for the final evidence commit. No remote. Session services verified at 127.0.0.1:8765 and :55487. They may stop with session teardown. Run demo.ps1 for preflight, README.md for restart. No continuous job assumed.

**Decision: demonstration only.** Latest path uses a fake Chrome input device with a synthetic WAV, typed clarification, second WAV, desk correction, explicit browser assent, simulated identity check and review approval. Scripted handoff uses the actual isolated P02 routes and native case timeline. Latest received F50 x 2 each. ERP intentionally unavailable, so no commercial clearance. Real audio, staffed transfer, lawful provider access and buyer acceptance absent. No live personal or buyer data.
Last successful commands include tests/check.py, tests/mail.py, tests/restore.py, node tests/browser.cjs and tests/p02.py with --exercise --browser --race. See evidence/INDEX.md. No changes allowed in P02Second, existing containers, private state, historic references or P01/P03. The synthetic review exception applies only to the scoped sandbox runner under runtime/p02. No unknown receipt should be retried.
Next engineer should benchmark a broader lawful offline recognizer on new frozen speaker-disjoint data, measure microphone-to-speaker latency with approved synthetic playback, retain audio_hold, and implement monitored mailbox notifications with signed deduplication. No public activation. See ROADMAP.md and docs/ACCESS.md.

## Latest voice session
Core follow-up checkpoint 27d7011 plus cancellation and evidence changes. Use git log -1 for exact current revision. First handsfree ticket b8c8b67e-19cf-4692-874f-73984275650b → controlled P02 case 8d077eed08294073871931c9a942d0cc. Seven cases, zero orders/outbox at last inspection. Native E03 parsed V20 50 each. No live ERP. Tests/verify_voice.py validates this chain. Keep original handoff files intact when repeating handsfree by using --regression. Follow README for template generation. Device page ready for user-initiated test. Preserve the audio hold. No authorization for real recordings.

Phone practice checkpoint. Owner verified tones and all practice phrases except yes. Active phone.py on loopback 8771 now accepts yes correct as a second practice ending and preserves slots on undecoded readback. See tests/assent.py, tests/retry_phone.py and evidence/assent.json. Build the additional reference bank with python -m src.assent after python -m src.acoustic. Next step is owner retest in /talk. Keep practice disconnected from the ledger. AGENTS.md includes usage protocol. Use focused tests and check git log -1.

## Retell synthetic monitor handoff checkpoint

Supersedes the older Retell entries below that say automatic Retell-to-P02 transfer is unverified. `evidence/retell-auto-p02.json` records the later synthetic Retell Monitor run and isolated automatic sandbox transfer: F15 x 50 each, one Gateway human-review intake, P02 sandbox case status `HOLD`, ERP unavailable, orders=0, outbox=0, cached replay. P02 runner is pinned to the separate module snapshot and isolated DB; this does not touch P02Second's application data or any ERP. Supporting synthetic loopback and manual-review replay evidence is in `evidence/retell-loopback-auto-p02.json`, `evidence/retell-reviewed-p02.json` and `evidence/retell-reviewed-replay-p02.json`.

This is a bounded lab proof only, not production readiness or a real transaction. No new provider call is needed to switch Codex accounts. Continue from `HANDOFF.md`; retain all uncommitted work and keep runtime credentials/data private. Local branch `main` has uncommitted changes; inspect before editing. Apply `AGENTS.md` restrictions.

Phone /talk now has a standalone final-turn F15 x 50 practice button with visible rejection reason and manual exit. Real owner yes correct failed before this change. Retest only final turn, no ledger or approval. To run tests/phone_example.cjs first synthesize runtime/test-yes.wav with src.voice.speak("yes correct"). See evidence/phone-example.txt.
Latest priority supersedes further phone tuning. Retell SDK local test passed. Remote disabled pending account, eligibility and zero-spend verification. See docs/MANAGED.md.
Retell workspace and USD 10 trial visible per owner. No hosted test yet. Four-turn independent aiortc loopback passed including correction during playback.
Retell draft created and autosave observed. No publish, phone connection, remote call or API key. Owner ZDR action and billing verification pending. See docs/MANAGED.md.
Owner screenshot shows ZDR selected. Verify persistence. Retell-Synthetic.cmd --check passed. Isolated login and one synthetic web call still pending. No remote call yet.
Retell one Start Call attempt pending Chrome permission. ZDR and 60 s cap verified. Realtek permission preview conflicts with synthetic flags. No confirmed exchange. Check billing before retry.
Retell browser call completed, target failed. $0.118 trial usage. Updated draft untested remotely. No Gateway link. See evidence/retell-first.json.
Owner heard Cimo and rated it completely natural on call 1. Keep voice fixed for next comparison. Four additional local text ambiguity tests passed. Hosted correction retest pending.
Latest: call 3 accuracy mode read F15 x 50 back correctly. No customer confirmation. Local signed receiver and independent P02 RFQ exercise passed. See docs/MANAGED.md. No hosted webhook.

## Retell-to-Gateway synthetic review rehearsal • 2026-12-17
Owner verified a temporary HTTPS Quick Tunnel and entered the webhook key locally. Retell's saved custom function was tested from its function panel and returned HTTP 422 `invalid review request`. No request reached the review queue: the 100-ticket operator queue matched its pre-live snapshot. This is not a voice-call result. Keep the receiver's strict wrapped request, call ID, agent binding, and `web_call` checks; do not enable args-only. Current Retell docs describe wrapper fields `name`, `call`, `args` when args-only is off.

The dashboard still shows draft V0, unpublished. Local `tests/retell_ingress.py` and `tests/retell_edge.py` pass. The previous Quick Tunnel expired after its 10-minute window and its process is no longer active. A new review-only WAV is generated, 65 seconds long, with synthetic final assent and review request placed at second 48. Its SHA-256 is checked by `Retell-Review-Synthetic.cmd`. Desktop preflight passed. The optional local Playwright signal capture was blocked because Playwright is not present in the current Node runtime; no dependency was installed. Next: owner enters the webhook-badged key into a fresh local Retell-Webhook.cmd window; then update the saved function URL and run one synthetic web call, checking status and queue before closing the tunnel. No publication or P02 write.

## Cloudflare retry diagnosis • 2026-12-17
The owner showed `Quick Tunnel was not reachable` after entering the key locally. Cloudflared's DNS, API 443, and outbound TCP/UDP 7844 prechecks pass. A temporary tunnel to an empty local HTTP page was created and fully stopped. Its direct HTTPS probe returned 404 once and `ConnectError` in a later run, so the failure is intermittent/environment-dependent; no proxy change is justified yet. Windows System Proxy is disabled; Hiddify is running but its UI could not be inspected because Computer Use denied access. No Hiddify or Windows proxy setting was modified. `retell_tunnel.py` now allows 90 seconds for startup and prints sanitized transport/status diagnostics. No live Retell webhook or call was sent during this diagnosis.

## Active continuation • 2026-12-17
Continued voice work on local synthetic-only paths. `tests/mobile_ui_mock.cjs` now tests the phone UI with mocked audio and WebSocket: corrected F15 x15→F15 x50, exact confirmation/readback, one fixture receipt, and five refusal states with zero submissions. Python transcript suites passed: 866 flexible cases, 624 complex cases, and two saved synthetic transcript replays with unsafe changes rejected.

Acoustic decoder evaluation is still blocked in this host session: `outputs/.deps/pocketsphinx` returns Access denied and the configured Python cannot import it. Do not change ACL or install packages. The UI mock is not an ASR accuracy result. Next valid step is run the decoder through an already authorized host context or resolve permissions through the owner; keep all voice proposals on hold until independent speech accuracy can be measured. No paid Vapi/Retell calls, P02 writes, or external network calls in this continuation.

## Retell access recheck • 2026-12-18
The user repeated the minimal `POST /v3/list-calls` diagnostic using the local secure key prompt. At 2026-12-17 23:14 UTC, the no-key control returned 401 JSON and the authenticated request returned 200 JSON. The script discards the response body and does not save the key; no call was started. This confirms authenticated access to the minimal list endpoint and means the prior HTML 403 did not recur in this run. It does not establish that the filtered query, call records, Monitor WebSocket, or Retell-to-Gateway callback works. Do not send a support reply yet; user deferred it.

The user confirmed the filtered `Retell-Monitor.cmd --access-only` request returned the same 401 JSON control / 200 JSON authenticated result. The script validates that `items` is a list, withholds call details, and starts no call. Filtered list access is confirmed; Monitor WebSocket and live webhook delivery are not. The mocked Retell SDK regression passed with `PYTHONPATH=runtime/monitor-deps;runtime/retell-desktop-deps;.`: live creation remains disabled in the test, and malformed/redirect/401/429/503 responses fail closed without retry.
Local Gateway health timed out. The lab bootstrap reached the PostgreSQL driver using the accessible `runtime/p02-deps` copy, but found an orphaned `runtime/pg/postmaster.pid` referencing PID 5560 with no matching process and no listener on 55487. Following README, do not delete the PID file or alter the database state; local integration tests remain blocked until the lab owner resolves this safely. No ACL or package was changed. Existing synthetic Retell ingress evidence remains valid, but live Retell→Gateway→P02 is not established.
Added and passed `tests/retell_ingress_unit.py` using only the available desktop dependencies and in-memory ASGI. Nine invalid signed-envelope cases are rejected before enqueue; two valid requests produce the same review-only ticket/event; transcript is withheld, and no confirmation/order is produced. This improves contract coverage but is not an integration or provider-delivery test.

## Lab recovered 2026-12-18
Supersedes the stale PID blocker. Verified PyPI pgserver 0.1.4 wheel in runtime/pg16, PostgreSQL 16.2 recovered existing cluster via pg_ctl with original loopback options. Gateway FIXTURE health db=1. Signed ingress and edge passed, separate P02 monitor-fixture replay held with one intake and zero orders/outbox. No live Retell delivery. For normal clean restarts use lab.py and gateway.py without .deps in PYTHONPATH on this host. Speech dependencies remain unverified.

Retell hosted synthetic Monitor connected twice. Second call rejected on intent only. Manually projected reviewed readback fe2873d3bf to callback, scripted E03 sandbox hold verified and replayed. See evidence/retell-reviewed-p02.json and retell-reviewed-replay-p02.json. Keep intent check strict. Change synthetic opening before next trial. Mock scoped to test session only.
## Current demo checkpoint · 2026-12-20

Latest verified result: PocketSphinx 5.0.4 installed locally in runtime/voice-deps. Chrome fresh synthetic decoding and desk voicemail replay passed. See evidence/guest-demo.json. An invitation remains scoped to the local desk. External access, real phone and live personal voice require separate scope.

Use PowerShell 7 from outputs and run ./Start-Demo.ps1. See docs/PILOT.md. Gateway FIXTURE and PostgreSQL recovered. Chrome narrow viewport tests/guest_demo.cjs verified revision conflict, operator correction, verifier, approval, role isolation and saved P02 receipt. Guest reference adefe66a85 ended locally. Five-turn recorded sample 6816029732 reached human review with F15 x 50 after a correction. The recorded path checks each WAV digest against evidence/dialog.json. It reuses historical recognition. Fresh recognition is a distinct option and defaults to manual review on decoder failure. Check runtime/voice-deps before using it. Phone testing deferred until late in the project. Local invitations only. Earlier account-switch and tunnel notes are historical.

## Live guest and management checkpoint

Chrome at 390px, synthetic MediaStream through AudioWorklet, local recognition and WAV replies passed manual (2c12c9e2f6) and hands-free (838d87ad0d) five-turn F15 correction. Desk receives a single human review event after explicit click. No new P02 submission. Dashboard totals checked against status distribution (726 before hands-free submission). Local only. External hosting and real telephony remain pending. See docs/PILOT.md.









‌
### 2026-12-24 18:19 — Mobile review confirmed
تأیید مالک از موبایل پس از Refresh status برای 5df45b9b4a ثبت شد. چرخه پورتال خصوصی، اصلاح F15 از ۱۵ به ۵۰، تأیید مشتری، بررسی و تأیید آزمایشی اپراتور و نمایش نتیجه نسخه ۴ موفق بود. سفارش واقعی ثبت نشد. رسید در آخرین بررسی local بود. این آزمون نیاز به تکرار ندارد.
راه‌انداز Start-Fenmere.cmd و ذخیره اختیاری DPAPI هنگام اولین اتصال بعدی، سیاست مهمان محدود به ایمیل و دعوت پروژه، New-CustomerInvite.cmd و Revoke-Customer.cmd و docs/PRIVATE_START_FA.md آماده شدند. آزمون محلی جداسازی، انقضا، حذف مجوز و JWT موفق. پورتال مجدد اجرا شد، ناشناس ۴۰۳ و تونل ۴ اتصال. نیازمند آزمون ورود مالک پس از تغییر، ایمیل مجاز مشتری و تست روی حساب دوم و ریست واقعی. توکن قبلی در حافظه تونل جاری است.
ورود موبایل مالک تا صفحه دعوت موفق. ایمیل دوم دریافت شده، سیاست Cloudflare و QR مهمان هنوز منتظر تنظیم است. تغییر وابستگی در docs/DEPENDENCY_REVIEW_FA.md و بسته runtime/voice-preview.zip سه فایل، تست موبایل شش کلیپ و صفر درخواست شبکه. نسخه‌های اصلاحی در runtime/core-isolated/patched. قبل ارائه اجرای Start-Fenmere.cmd و بررسی مالک.
مالک برای آزمون مهمان 74671c13fd پس از ورود موفق به Fenmere با ایمیل دوم، خطای ۴۰۳ در ریشه دامنه را گزارش کرد. آزمون جداسازی فهرست پروژه‌ها برای این مهمان موفق بود.
آزمون قطع دسترسی مهمان در پورتال محلی با هویت ساختگی و Gateway آزمایشی واقعی ۲۰۰ سپس ۴۰۳ پس از ابطال و ۴۰۳ پس از حذف مجوز. دعوت مهمان دوم 74671c13fd با نتیجه active=False باطل و مجوز محلی حذف شد. تست نشست قبلی گوشی باقی است. QR بدون Pillow و کنترل SHA256 شانزده فایل PocketSphinx پیش از بارگذاری افزوده شد. آزمون QR و تشخیص ۵۰ و انقضای محلی موفق. دو هشدار نسخه همچنان باز و محدودند. DPAPI هنوز ذخیره نشده است.
مالک ۴۰۳ همان نشست موبایل پس از لغو دعوت مهمان دوم را تأیید کرد. آزمون قطع دسترسی مهمان موفق و بسته شد. Save-Tunnel.cmd برای ذخیره DPAPI حین تونل فعال اضافه شد.
۴۰۳ موبایل بعد لغو تأیید شد. خواندن DPAPI واقعی موفق، Start-Fenmere بررسی پاسخ ۴۰۳ و اتصال آماده دارد. راه‌اندازی اتصال دوم توسط محیط مسدود شد. مالک Test-Reconnect.cmd را با تونل روشن اجرا کند، سپس 20242/ready را بررسی کن. ریست ممنوع.
اتصال جایگزین با توکن ذخیره‌شده روی 20242 چهار اتصال آماده داشت. اتصال قبلی 20241 متوقف شد. Start-Fenmere.ps1 اتصال جایگزین و انسداد ناشناس را تأیید کرد، دامنه ۳۰۲ به Access داد. بدون ریست. اجرای بعدی با Start-Fenmere.cmd انجام شود. آزمون بوت سرد انجام نشده است.
