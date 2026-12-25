# AI Voice Gateway

**Fenmere** is a private demo for UK HVAC teams that handle requests for quotation (RFQs). It turns a spoken enquiry into a line that a caller can check and an operator can review.

> “I need fifty Filter 15 units.”
>
> The product is **F15**. The quantity is **50**. If the caller changes the quantity, the product code should stay the same.

The [v1.0 demo](https://github.com/mahdi-eqbal/ai-voice-gateway/tree/v1.0-demo) uses fictional enquiries. Approval records a local review result. It does not issue a quotation, reserve stock, take payment or place an order.

## Follow an enquiry

| Stage | What happens |
| --- | --- |
| Capture | The caller opens a time-limited invitation and speaks the product and quantity in separate turns. |
| Check | The gateway reads back the proposed line. The caller can correct it, cancel or ask the desk for help. Unverified details require clarification. |
| Submit | The caller explicitly sends the enquiry for review. The operator checks the line and returns it for confirmation. |
| Verify | The caller confirms the current revision. A verifier reviews it, and the caller can refresh the status on mobile to see the outcome. |

## How Fenmere works with P02

[**P02 · AI Opportunity to Order**](https://github.com/mahdi-eqbal/p02-ai-opportunity-to-order) is a separate private project. Fenmere handles the conversation and the caller’s confirmation. P02 provides the downstream case review workflow. The standard mobile demo runs independently of P02.

The [integration runner](tests/p02.py) loads selected P02 modules from pinned commit [80a288a](https://github.com/mahdi-eqbal/p02-ai-opportunity-to-order/commit/80a288a5e15f953ccd671db3d34a168335610a5e) into an isolated test database. It submits a synthetic text enquiry for E03 review and reads the resulting case through the in-process API. It leaves the original P02 checkout and database untouched.

The gateway associates a delivery receipt with the ticket and its contents. Replaying the same submission should return the same receipt. A changed payload is rejected. If delivery is uncertain, the desk must reconcile the case before retrying. The exercise stops at review and never invokes order execution.

See the [guided handoff](evidence/guided-p02.json) and [mobile replay](evidence/mobile-f49fe17085-replay-p02.json) for recorded examples.

## Run a private demonstration

On the configured Windows host, launch [Start-Fenmere.cmd](Start-Fenmere.cmd) and open the [local operator desk](http://127.0.0.1:8765/). The launcher expects the existing PostgreSQL database, local runtime, owner configuration and saved Cloudflare Tunnel credentials.

1. Allow the guest through Cloudflare Access and create a 30-minute invitation with [New-CustomerInvite.cmd](New-CustomerInvite.cmd).
2. Open the full invitation on the guest’s phone. If the portal requests an invitation after sign-in, reopen the full link in the same tab.
3. Start the voice demo. Say “Filter fifteen” and then “Fifty each” at the respective prompts. Check **F15 × 50** before sending it to the desk.
4. Complete the review, refresh the mobile status and revoke the invitation with [Revoke-Customer.cmd](Revoke-Customer.cmd). Remove the temporary guest permission from Cloudflare Access.

For an offline walkthrough, extract the separately distributed **Customer-Preview.zip** and open **Start.html**. The recorded examples run without a live desk.

## Project guide

| Resource | Purpose |
| --- | --- |
| [Customer overview](docs/Fenmere.pdf) · [Presenter notes](docs/Presenter.pdf) | One-page introduction and five-minute walkthrough |
| [Local lab reference](docs/LAB_REFERENCE.md) | Development setup, synthetic fixtures, device exercises and optional P02 checks |
| [Architecture decisions](docs/ADR.md) · [Requirements](docs/requirements.md) | Design rationale, roles and review rules |
| [Evidence index](evidence/INDEX.md) | Recorded checks and their scope |
| [Recovery guide](docs/RECOVERY_SHOW_FA.md) · [Dependency review](docs/DEPENDENCY_REVIEW_FA.md) | Operator recovery instructions and outstanding dependency findings, in Persian |

Keep credentials, invitation links, recordings and database files out of Git. Use only fictional details in demonstrations.
