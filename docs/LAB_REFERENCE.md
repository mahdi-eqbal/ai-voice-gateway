# Fenmere lab reference
These development notes describe the local fixture and device labs. Run commands from the repository root. See the [current demo guide](../README.md) for private presentations.
English UK HVAC RFQ lab. Synthetic, single local caller identity. No live orders, quotes, payment, stock or customer lookup. See PROJECT_STATE.md, ROADMAP.md, docs/ADR.md and docs/PROGRESS_LOG_FA.md.

## Windows lab
Run PowerShell 7 from this folder. This desktop already has .deps. For a fresh isolated copy use Python 3.12 x64 and install requirements.lock into .deps using pip --target .deps -r requirements.lock. Use the same user for all processes. Do not copy runtime to a new host. Do not share the machine or deploy as a service.
~~~powershell
$p = "$env:USERPROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$env:PYTHONPATH='.deps;.'
& $p lab.py
~~~
The database runs in the foreground on 127.0.0.1:55487. In a second terminal repeat the first two lines then run
~~~powershell
& $p gateway.py
~~~
If already active, check http://127.0.0.1:8765/health first. A stale PID needs investigation. Never delete a PID file or stop an unrelated process. Stop Gateway with Ctrl+C in its own console then run `& $p lab.py stop` from the project. Set INTAKE=off or REVIEW=off in the process environment before restart to disable intake or desk writes. .env.example is illustrative. These commands start the local lab only.

## Synthetic walkthrough
Open http://127.0.0.1:8765/ in separate tabs. Use the matching generated runtime/caller.key, desk.key or verifier.key privately in the Lab key field. Never send or capture keys. The local identities are simulated roles. Only use the provided synthetic WAVs with this lab. Do not authorize personal recording.
1. Caller enters "quote filter" then loads runtime/clip3.wav. Look for an unverified F50 proposal and disabled confirmation.
2. Desk opens Review queue, replays the clip and uses Correct with "quote F50 2 each". Match the ticket. Caller selects Check corrections then confirms the displayed revision. An ambiguous request belongs in callback, where desk acknowledges it.
3. Verifier refreshes queue and attests a simulated contact check. Desk refreshes and approves review only. The HTTP app has no external delivery button.
4. New enquiry starts a new ticket without losing history. For a complete reset use a fresh checkout with a new runtime after stopping this lab. Preserve the previous runtime separately under access control. Never reset P02.

## Verification
In a third PowerShell session with the same variables, run tests in sequence against the isolated service. These append synthetic cases. The mailbox test expects an empty pending queue. Only the explicit P02 command below creates P02 test records. Browser tests use installed Chrome and Node Playwright.
~~~powershell
& $p tests/check.py
& $p tests/mail.py
& $p tests/receipt.py
& $p tests/evaluate.py
& $p tests/compare.py
& $p tests/sip_lab.py
& $p tests/load.py
& $p tests/restore.py
$env:NODE_PATH="$env:USERPROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules"
node tests/browser.cjs
node tests/latency.cjs
& $p commercial.py
~~~
Run `& $p voicemail.py ([guid]::NewGuid()) clip0.wav` for one synthetic delivery. Save and reuse the GUID for a retry. Running voicemail.py with no argument services up to ten jobs and expires old audio. No background scheduler.
Opt-in only after the browser test and integrity checks, from this approved desktop
~~~powershell
& $p tests/p02.py "$env:USERPROFILE/AppData/Local/P02Second/app" --exercise --browser
~~~
The runner snapshots selected tracked files via git show, checks the exact clean commit and uses ASGI TestClient with a test-only database factory. The default dry run omits --exercise and --browser. A lost receipt freezes delivery. Reconcile manually against SHA, ticket, operator and actual timeline before clearing any unknown outcome. Never retry by changing the payload.

## Scope
See docs/requirements.md for API and safety. Server and UI are prototype code. Pinned dependencies reflect this host, not a vulnerability assessment. Do not redistribute speech binaries, models or recordings before licence review.

## Guided voice update
Before using a fresh runtime, build synthetic references from this project root after creating runtime with lab.py. Use the same Python environment as above.
~~~powershell
& $p -m src.acoustic
& $p tests/dialog.py
node tests/dialog.cjs
node tests/handsfree.cjs --regression
& $p tests/cancel.py
& $p tests/turn_safety.py
& $p tests/voices.py
& $p tests/novel.py
& $p tests/paired.py rerun
& $p tests/shift.py
node tests/device.cjs
~~~
The generated bank, noisy, phone and dialog NPZs stay in runtime. No template bank means grammar-only fallback with materially weaker recognition. Run the builder as a standalone process. Its input is locally generated speech, no microphone or existing customer data. Tests write local evidence.

The main lab retains synthetic media. Use the caller key and Guided conversation with synthetic inputs only. Start guided call begins a new ticket, listens after each completed prompt and stops on review, callback, cancel, silence, page hiding, interruption or the 8-turn limit. Push-to-talk also works with the context checkbox. Example sequence is quote filter → filter fifteen → fifteen each → change quantity to fifty each → change product to valve twenty → yes. Use human for a callback or cancel to close. Voice yes has no commercial authority. Desk users can review each turn under Turn history before entering the full correction.

For hardware only, visit http://127.0.0.1:8765/device in a private quiet room with speaker output low. This separate diagnostic does not use a lab key, upload or persist sound. Click once and grant microphone access. Listen for four tones. Report the audible count and displayed count separately. It cannot certify speech accuracy, echo handling or latency.

## Android hardware preflight
Run phone.py with the above Python from this folder. In desktop Chrome use chrome://inspect/#devices and USB forwarding from port 8771 to 127.0.0.1:8771. On the trusted Android device open http://localhost:8771/ in Chrome. Only static diagnostics are available. Disable forwarding and USB debugging afterwards. Do not expose the Gateway or forward its port. tests/phone.cjs checks the synthetic loop at mobile width. Physical Android pending.

### Android conversation practice
With phone.py active and the existing 8771 reverse connection, visit http://127.0.0.1:8771/talk on the phone. Root remains a static tone check. Only the owner may use their own voice in this explicitly scoped test, in private with fictitious phrases only. Start each turn manually and wait for playback to finish. Stop clears the screen and cancels capture. Each clip is sent to the desktop via ADB forwarding, up to 8 seconds, processed in memory without application-level audio/transcript persistence. Signed state has a three-minute lifetime and a ten-turn ceiling. No ledger, case creation, service accounts or outbound processing. No pilot use. Close the tab, press Enter in the connector and disable wireless debugging when finished.

For the optional phone readback recognizer run python -m src.assent from the project root using the configured lab Python after building the acoustic bank. A blank readback keeps prior slots for retry. Say yes correct to finish a practice or no to correct. Only the ephemeral phone path uses this recognizer.

