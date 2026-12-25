# Evidence guide
All inputs synthetic. Local paid API cost zero. Single desktop. No human reviewer study. See README for commands. JSON timings in ms unless noted. Do not equate transcript matches with completed business tasks.

|Evidence|Interpretation|
|---|---|
|host.txt, compose.txt|Initial RAM and CPU feature probe. Compose syntax only.|
|first.json, run.json|tests/check.py initial 5/10 and tuned 10/10 clips. Baseline frozen at 9184968. 12 clear, 18 holds and 20 race pairs. Nearest-rank file p95 includes local HTTP and persistence. RTF is processing time / audio duration.|
|browser.png, worklet.txt|Chrome fake device, ambiguity, second WAV, desk correction and explicit confirmation. stream.txt is a separate earlier Web Audio injection.|
|before-interrupt.json, before-normalize.json, latency.json|Click-before-speech error, first VAD run, then leading silence aligned. Final 10 turns p50 1283 ms, p95 1377 ms. Nine DOM pause estimates include two negative values due to approximate clock alignment. Physical barge-in unverified.|
|eval.json|120 synthetic input scenarios frozen at 5b96d8e. Raw decoder 97/120 correct disposition or exact clear tuple. 49/60 clear. Similar voices and wording overlap tuning. Failure cases include malformed PCM. Not a speaker-disjoint acceptance set.|
|dtw.json|105 paired synthetic WAVs with same bytes for both engines. Decoder CPU wall time, excludes TTS and DB. PS 50/60 clear and 36/45 correct abstention. DTW 35/60 and 34/45. No unsafe media approval.|
|sip.json|Handmade SIP dialog and paced RTP over loopback. No trunk.|
|restart.txt, mail.txt, receipt.txt|Gateway restart replay, lease and callback tests, in-memory receipt fixture.|
|p02.json, browser_p02.json, p02-race.json|Separate native P02 ASGI tests. E03 without credentials rejected. Intake held. A deliberately lost acknowledgement was reconciled against source hash before receipt caching. Same bytes concurrent, different tickets same fields, changed payload denied at adapter. No ERP calls succeeded.|
|load.json, restore.txt|60 requests at four workers, separate 12-way replay, negative tests. Disposable DB restore verified ordered result digest for 829 records at drill time. Not a soak or full application recovery.|
|economics.json|Hypotheses, no buyer outcomes.|


Run tests/verify_pack.py to check the linkage between the most recent saved worklet trace and the browser P02 result. Run it before regenerating partial evidence. models.sha256 records the local PocketSphinx model files and synthesis DLL. No vendor calls.

## Guided voice follow-up
Run tests/verify_voice.py to compare SHA-linked inputs and the native receipt. No human recordings. Later clean files are tuning results. Disposition counts below are exact tuples on clear phrases plus abstentions on the rest.
- control → final-audio 97/120 → 116/120. Clear 49 → 56 of 60. All 60 remaining held. variant, expanded, acoustic, adaptive and channels record experiments, including failures.
- shift-first → shift-adaptive → shift 30 → 43 → 46 correct of 60 speed/noise trials. Eight final abstentions and six wrong proposals.
- voices-first → voices 16 → 35 correct dialogue states of 35 across five eSpeak variants. novel → cancel 46 → 48 of 48, with the expected terminal cancellation changed from callback to cancelled. These are development results. No general speaker accuracy inferred.
- handsfree and live-regression each show one click and six media inputs with six completed playbacks. guided.png and guided-latest.png are Chrome captures. browser-dialog and conversation.png cover manual per-turn start with synthetic stream. dialog.json is the HTTP test. guided-p02 links the first browser ticket through scripted review to a held native case. history.txt and cancel.txt verify access and terminal semantics.
- device.txt is a synthetic Web Audio loop. Physical devices pending. synth.txt covers repeated synthesis. sip-final is a single loopback smoke test. Latest run.json includes competing browser work. Earlier latency.json predates the new decoder.
providers.json shows local read-only tool replays. retell-sdk.json shows official SDK plus loopback media with fake signaling. No hosted agent evidence.
rtc.json documents four synthetic local WebRTC turns, including one playback interruption. Timing includes deliberate test delay on turn four.
retell-preflight.json covers local prompt catalog match and synthetic input durations only. Dashboard observations recorded in docs/MANAGED.md.
retell-input.json records local synthetic Chrome input energy windows only. No vendor session.
retell-input-default.json uses Chrome default audio constraints. Reproduce with node tests/retell_input.cjs --defaults. Measures activity only.
retell-first.json is the first hosted call observation. tests/retell_correction.py checks local logic independently.
retell-comparison.json covers hosted calls 2 and 3. retell-review.json manual projection. retell-ingress.json signed local ASGI replay. rfq-fixture-p02.json independent scripted approval, isolated P02 hold.
retell-webhook-rehearsal.json records the 422 panel probe, zero queue delta, expired temporary tunnel, local test status and review-only synthetic audio digest. It does not show a live voice-to-Gateway success.
