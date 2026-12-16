# Fenmere | Business Voice Gateway
English UK HVAC RFQ lab. Synthetic, single local caller identity. No live orders, quotes, payment, stock or customer lookup. See PROJECT_STATE.md, ROADMAP.md, docs/ADR.md and docs/PROGRESS_LOG_FA.md.

## Windows lab
Run PowerShell 7 from this folder. This desktop already has .deps. For a fresh isolated copy use Python 3.12 x64 and install requirements.lock into .deps using pip --target .deps -r requirements.lock. Use the same user for all processes. Do not copy runtime to a new host. Do not share the machine or deploy as a service.
~~~powershell
$p = 'C:/Users/BahaRayaneh/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
$env:PYTHONPATH='.deps;.'
& $p lab.py
~~~
The database runs in the foreground on 127.0.0.1:55487. In a second terminal repeat the first two lines then run
~~~powershell
& $p gateway.py
~~~
If already active, check http://127.0.0.1:8765/health first. A stale PID needs investigation. Never delete a PID file or stop an unrelated process. Stop Gateway with Ctrl+C in its own console then run `& $p lab.py stop` from the project. Set INTAKE=off or REVIEW=off in the process environment before restart to disable intake or desk writes. .env.example is illustrative. External transport is absent by design.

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
$env:NODE_PATH='C:/Users/BahaRayaneh/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules'
node tests/browser.cjs
node tests/latency.cjs
& $p commercial.py
~~~
Run `& $p voicemail.py ([guid]::NewGuid()) clip0.wav` for one synthetic delivery. Save and reuse the GUID for a retry. Running voicemail.py with no argument services up to ten jobs and expires old audio. No background scheduler.
Opt-in only after the browser test and integrity checks, from this approved desktop
~~~powershell
& $p tests/p02.py 'C:/Users/BahaRayaneh/AppData/Local/P02Second/app' --exercise --browser
~~~
The runner snapshots selected tracked files via git show, checks the exact clean commit and uses ASGI TestClient with a test-only database factory. The default dry run omits --exercise and --browser. A lost receipt freezes delivery. Reconcile manually against SHA, ticket, operator and actual timeline before clearing any unknown outcome. Never retry by changing the payload.

## Scope
See docs/requirements.md for API and safety. Server and UI are prototype code. Pinned dependencies reflect this host, not a vulnerability assessment. Do not redistribute speech binaries, models or recordings before licence review.
