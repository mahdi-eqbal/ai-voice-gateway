# Managed browser evaluation • 2026-12-16

First choice for a bounded synthetic trial is Retell. Its [v3 server-issued session](https://docs.retellai.com/api-references/create-web-call) supports a duration limit and [basic attributes only](https://docs.retellai.com/api-references/create-agent). Browser SDK 3.0.5 worked in Chrome with a local peer. No quality, accent, accuracy or latency ranking is possible yet. [Retell pricing](https://www.retellai.com/pricing) advertises $0.07–0.44/min. [Vapi pricing](https://vapi.ai/pricing) lists $0.05/min hosting plus selected providers. These are different cost bases. Verify actual configuration and remaining prepaid credit before testing.

[Retell terms](https://www.retellai.com/legal/terms-of-service) and [Vapi terms](https://vapi.ai/terms-of-service) apply to the real customer and use. No specific Ireland exclusion identified in reviewed terms. Account acceptance and eligibility remain unverified. [Retell compliance](https://docs.retellai.com/general/compliance) says operations are outside the EU. [Vapi EU](https://docs.vapi.ai/security-and-privacy/eu-region) requires Premier. Check [Vapi data flow](https://docs.vapi.ai/security-and-privacy/data-flow) including logs and subprocessors. If EU processing is required, hold this trial for review. No personal voice, customer data, phone number, public webhook or P02 connection in this exercise.

## Rehearsal

Use a dedicated sandbox agent with no webhooks, tools, phone transfer or external integrations. Disable recordings, transcripts and logs, inspect retention and verify the published version. Use only a verified free balance with no payment or automatic recharge. One synthetic browser session capped at 60 seconds, abort on ambiguity or any payment prompt.

Agent instruction for both candidates

> Disclose that this is a simulated automated quote desk. Ask for the product, then the quantity in each. Valid items are filter fifteen F15, filter fifty F50 and valve twenty V20. Ask when uncertain. Repeat product and quantity after any correction. Acknowledge a request for a human and stop. Never claim to place an order, approve, transfer or provide price or availability.

Use fixtures/dialog.json through the first four turns. Expect product clarification, quantity request, F15 × 15, then F15 × 50. Measure response onset, exact fields and cost. No live evidence until a verified remote response.

## Reproduce from the project root

Use project Python with PYTHONPATH=.deps;. and the running lab. Run python tests/providers.py and python tests/retell_web.py. The first projects only [Retell function](https://docs.retellai.com/build/single-multi-prompt/custom-function) and [Vapi tool](https://docs.vapi.ai/server-url/events) fields into a restricted schema. Never expose replay as a webhook. Signature verification, replay control and a separately approved endpoint would be required. The second injects mock HTTP only.

Run python tests/install_sdk.py then node tests/retell.cjs with Playwright available. This uses the [server-created session adapter](https://docs.retellai.com/deploy/web-call) in the actual SDK. A local Chrome peer replaces cloud signaling and audio. No external ICE servers. Both tracks play the same synthetic sample, not a conversational response. The compatibility adapter is deprecated in SDK source, so keep the pinned version and retest on upgrade.

Dashboard checkpoint. BVG Lab - RFQ English 01 is an unpublished single prompt draft using Tell 1 and Cimo (US English). Duration 1.0 m, estimated $0.105/min. Initial storage Everything, Keep forever. Hold until owner selects ZDR and billing and synthetic input are checked. Local tests/retell_draft.py validates fixtures only. The server fixture uses latest_published and cannot target this draft.
Billing follow-up. Trial credit USD 10 observed and the UI invites enabling auto-recharge. No payment settings changed. No call started.
First hosted call supersedes pending status. See evidence/retell-first.json. Draft now appends fixtures/retell-rfq-addendum.txt to the original prompt. Local regression only, no second call authorized. Check clarification on unseen ambiguous input before release.

## Retell review boundary

Calls 2 and 3 used the same timed synthetic input. Accuracy mode produced the intended final readback on call 3. No confirmation followed. Keep Cimo, accuracy mode and the existing prompt for now. No keyword boost or additional call was needed. See evidence/retell-comparison.json. Exact utterance matching on a single repeated sample is not a population accuracy estimate.

The draft still has no external tool. tests/retell_review.py uses a manual projection. tests/retell_ingress.py uses FastAPI TestClient with synthetic signed wrapped requests and the running Gateway. The separate tests/p02.py --exercise --rfq-fixture path scripts an independent synthetic approval. Never infer approval from a readback.

The owner approved a bounded synthetic HTTPS rehearsal for the dedicated unpublished test agent. Expose only POST /retell/v1/review with edge rate and size limits, no request body logs, strict agent binding and a time-limited test window. No direct access to P02, PostgreSQL or operator routes. Gateway receives one human-review draft only. Keep all unconfirmed items on the desk. Use a single final review request per call. No automatic retries after uncertain writes. Only synthetic content may be used.

Protocol references [custom functions](https://docs.retellai.com/build/single-multi-prompt/custom-function) and [raw signature verification](https://docs.retellai.com/features/secure-webhook).

## Temporary tunnel rehearsal

Retell-Webhook.cmd starts a single-use review receiver in the user desktop session. The user enters the Webhook-badged key into a masked prompt. The launcher verifies the Cloudflared binary and HTTPS reachability before reporting it. The URL lasts for the process, at most ten minutes. The schema is in fixtures/retell-review-tool.json. Keep Payload args only off. The receiver accepts one distinct review per run. It forwards a review-only event using the existing caller identity on loopback. P02 receives nothing from this path.

During the current rehearsal, the owner verified HTTPS. Retell's custom-function panel test reached the receiver but received HTTP 422 `invalid review request`; the endpoint did not enqueue anything. Retell's current custom-function docs specify that args-only off sends `name`, `call`, and `args`; the receiver intentionally requires call ID, bound agent ID, and `web_call`. The panel's test request was not a voice-call proof, and its payload was not logged. The signed local contract tests still pass. The draft remains unpublished. The ten-minute tunnel expired and no Cloudflared process is running.

Network diagnosis found DNS, Cloudflare API 443, and tunnel TCP/UDP 7844 prechecks all passing. A temporary tunnel to a blank local test page was created and stopped. HTTPS through it returned the expected 404 once; a later run raised a connection error, so reachability is intermittent or environment-dependent. Windows System Proxy is disabled; Hiddify is running. The Computer Use layer denied inspection of the Hiddify window, and no proxy setting was changed. `retell_tunnel.py` now waits up to 90 seconds and records sanitized Cloudflared errors and HTTP status codes. Retest the authorized integration with this diagnostic build. Do not retry the panel-only custom-function test. See [custom-function request spec](https://docs.retellai.com/build/single-multi-prompt/custom-function), [Retell signature verification](https://docs.retellai.com/features/secure-webhook), and [Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/).

Retell-Review-Synthetic.cmd verifies the review-only test track SHA-256 before starting Chrome with a one-shot fake microphone source. The track is synthetic and contains five fixed phrases; the last phrase confirms the final readback and explicitly requests human review. The previous four-phrase track is unchanged. The local browser signal check could not run because Playwright is absent from the current Node runtime; no package was installed. The launcher hash check and desktop dependency preflight pass.
If the desktop launcher cannot import Starlette, run tests/prepare_retell_desktop.py from the project root using the workspace Python. It copies pinned dependencies into the desktop runtime under inherited permissions. The launcher preflight checks imports before prompting for the key. Retell-Webhook.cmd --check performs the preflight alone.

## Later synthetic Monitor-to-sandbox checkpoint

Supersedes earlier statements in this document and the progress log that automatic transfer had not been proven. `evidence/retell-auto-p02.json` records a later authenticated Retell Monitor synthetic voice run followed by automatic local Gateway review intake and the restricted P02 sandbox runner. Exact synthetic line: F15 x 50 each. P02 result: `HOLD`; ERP unavailable; 18 cases/sources at that checkpoint; orders=0; outbox=0; duplicate returned cached receipt. The P02 runner used the pinned separate module snapshot and its isolated database. It did not write P02Second's application database or ERP. The local WebSocket-only synthetic peer result is separately recorded in `evidence/retell-loopback-auto-p02.json`.

Interpret this as an end-to-end laboratory path to a safe hold only. It is not a production connection, ERP clearance, order, or authorization for real customer calls. Do not repeat a hosted call merely for a Codex account change. Use `HANDOFF.md` for account-switch steps and credential boundaries. The historical Retell draft/account configuration is external to this worktree and was not changed in this checkpoint.
