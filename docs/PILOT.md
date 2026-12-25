# Limited RFQ diagnostic and demonstration

## Local presentation | four minutes

For the interactive alternative, create a fresh invitation and choose Start live voice demo. Use fictional English catalogue phrases with a synthetic microphone. Speak takes one turn. Hands-free conversation reopens the microphone after each spoken reply. Say “quote filter”, “filter fifteen”, “fifteen each”, “change quantity to fifty each”, “yes”. Check F15 × 50 before Send to desk for review. The desk receives a callback with a proposed line. Select Correct, choose the verified SKU, enter 1–99 units and use Preview line. Check both values and select Save for read-back. Ask the guest to refresh and confirm the latest revision. An invite allows twelve decoded turns within its original thirty minutes. Exit or switch tabs to stop. Use the dashboard with the desk role and select Refresh dashboard for all-time counts. Desk search covers all local requests, with 25 results per page.

On this machine runtime/voice-deps supplies pocketsphinx 5.0.4 and espeakng-loader 0.2.4. Chrome regression with synthetic streams uses tests/guest_voice.cjs and optional --handsfree. Both send a synthetic proposal for manual review, then cancel it and revoke the link on success.

From outputs in PowerShell 7 run `./Start-Demo.ps1`. Open the printed address privately. Prepare the desk and verifier in separate tabs using the corresponding local role keys. Share only the guest surface. Use Create local guest demo and Open guest view on this computer.

1. Play sample call. Explain the difference between filter model 15 and the corrected count of 50. Use Review before sending, then Send for read-back. The guided audio is a rehearsal. Submission creates a local text draft.
2. Find the guest reference on the desk. Correct the line if needed. Refresh the guest status and confirm the latest version. Verify in the verifier tab and approve the review on the desk. Refresh the guest view. This new example ends at Gateway.
3. Show the prior synthetic P02 example separately. Search f0fceabd8a and use Check P02 receipt. Match case 5f8738a88afb4f01809eaee291e41979 against evidence/retell-auto-p02.json. If the receipt is unavailable, use the dated evidence and label it historical. Describe the hold and zero orders.
4. With a fresh invitation, send the sample voicemail. Demonstrate desk replay and correction. Show the review counters for the latest queue. For a service outage use src/demo.html offline. Use the economics below as assumptions.
Offer a two-week shadow diagnostic to a UK distributor's inside-sales manager with maintained SKUs, a named desk owner and measurable voice RFQs. Proposed diagnostic £350, hypothetical setup £3,000 only under separate agreement. No customer data or outreach approved. Use approved synthetic cases first. Convert only on evidence, price support, usage and hosting separately, define business hours, named incident contact and usage cap before signing. Changes to SKUs, channels, retention or integrations require written scope and acceptance changes. No autonomous pricing, reservation, order, marketing or payments.

## Economics
commercial.py implements reference/Discovery-20261216/07-Economics.md assumptions. Monthly net = eligible volume × (realized saved labour per call less metered minutes × rate) less fixed costs. Failed attempts include manual time plus a minute. Base 900 at 3 minutes, 75% success, 6 manual vs 2.5 review minutes, £24/hour, £300 fixed and £0.08/min produces £339/month at full realization and minus £88.50 at half. One extra paid minute further reduces the latter to minus £160.50. Low/high at full realization are minus £166 and plus £3,426. No measured revenue or savings. Before pricing, replace bundled costs with actual STT, inference, TTS, phone and transfer legs, retries, storage, monitoring, hosting, support, peak concurrency and onboarding.


## Private demo storyboard
- 45 seconds. Play the synthetic ambiguous filter request and show why the RFQ waits for a reviewer.
- 3 minutes. Show audio_hold, correction, caller confirmation and simulated verification. Compare the exact parsed line with the P02 hold.
- 5 minutes. Trace event UUID, revision, receipt and intake timeline. Demonstrate lost acknowledgement, stale edit and recovery using a disposable lab.
- 90 seconds. Show corrupt voicemail, callback ownership and restore digest. Close on failed broad accuracy and the decision to retain review.
Keep credentials and machine paths off screen. No public media, claims of telephony or customer results. No paid pilots until engineering and compliance gates pass.



