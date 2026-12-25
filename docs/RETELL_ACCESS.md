# Retell support request

Hello Retell Support,

Our workspace dashboard and earlier browser audio tests worked. Our server client receives HTTP 403 with Content-Type text/html on POST https://api.retellai.com/v3/list-calls both with a private workspace key in the Bearer header and without credentials. We have not established whether the key was evaluated.

A separate unauthenticated probe at 2026-12-17 11:38:56 UTC returned HTTP 403, Server awselb/2.0, Content-Length 118. Can you check whether an edge or workspace access policy is blocking this request and advise the supported steps for List Calls and Monitor Call WebSocket access? We can provide workspace details via the authenticated support channel.

Thank you.

## Reproduction for Retell engineering

The application sends POST https://api.retellai.com/v3/list-calls with Content-Type application/json and Authorization Bearer <REDACTED>. Its JSON payload with the agent identifier removed is

```json
{"limit":2,"filter_criteria":{"agent":[{"agent_id":"<REDACTED>"}],"call_status":{"type":"enum","op":"in","value":["ongoing"]}}}
```

The authenticated attempt returned 403 text/html. We do not have a timestamp or request ID for that attempt. A separate minimal unauthenticated control using an empty JSON object returned the following headers. No X-Request-ID was observed.

```http
HTTP/1.1 403 Forbidden
Server: awselb/2.0
Date: Thu, 17 Dec 2026 11:45:43 GMT
Content-Type: text/html
Content-Length: 118
Connection: keep-alive
```

## Retest • 2026-12-18

A minimal request through the same desktop path returned HTTP 401 JSON without a key and HTTP 200 JSON with the private key. It used an empty `{}` body, discarded the response body, and started no call. The user then ran the filtered `Retell-Monitor.cmd --access-only` query with the key and confirmed its output matched the earlier 401/200 JSON result. That script only reports access and validates that `items` is a list; it does not display call details or start a call. This confirms acceptance of the filtered list request, but not Monitor WebSocket access or webhook delivery. No key or call contents were written to this document.
