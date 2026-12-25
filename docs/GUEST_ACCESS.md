# Local guest portal and phone rehearsal

Use PowerShell 7 from outputs on this PC. Run ./Start-Demo.ps1 then ./Start-GuestPortal.ps1 in a separate window if the relay is offline. Stop that relay with Ctrl+C. Open http://127.0.0.1:8765/ as desk. Choose Create local guest demo, then Open isolated guest portal. Use fictional data only. Invitations expire after 30 minutes. Exit clears the guest view. Revoke from the desk to invalidate the invitation. Keep invitation URLs and lab keys private.

## Offline phone rehearsal

Run ./Start-PhoneLab.ps1 -Outcome transfer_failed for a rollback preview. Add -Keep to retain one synthetic result and refresh the desk queue. Each invocation creates a new simulation. Busy, no_answer and transfer_failed request a callback. Answered and caller_cancelled create no task. The fixture also supports synthetic voicemail in isolated tests. No call is placed. Answered represents a disposition only.

## Future deployment

demo.gtmflow.co.uk is reserved in the plan only. The local relay accepts loopback only. Before remote use obtain explicit approval, implement a separate HTTPS origin policy and authenticated guest ingress, protect the desk and database from publication, disable caching, verify invitation expiry and revocation, and plan shutdown. Do not expose this local server.

Real telephony requires separate permission and budget, a number and carrier, validated inbound events mapped to stable call IDs, consent and retention rules, operator availability, a fallback route, duplicate handling, a shutdown procedure and an approved end-to-end trial. No purchase, transfer or recording is enabled here.
