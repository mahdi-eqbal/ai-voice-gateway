"""Signed Retell envelope to review-only projection, without a live Gateway."""
import hmac
import json
import secrets
import time
from fastapi.testclient import TestClient
from src.retell_ingress import receiver


key = secrets.token_bytes(32)
seen = []
catalog = {
    'F15': {'sku': 'F15', 'name': 'filter fifteen', 'unit': 'each'},
    'F50': {'sku': 'F50', 'name': 'filter fifty', 'unit': 'each'},
    'V20': {'sku': 'V20', 'name': 'valve twenty', 'unit': 'each'},
}


def lookup(sku):
    return catalog[sku]


def enqueue(event):
    seen.append(event)
    return {'ticket': event['ticket'], 'status': 'callback'}


app = receiver(key, 'agent_test', lookup, enqueue)
client = TestClient(app)
payload = {
    'name': 'request_rfq_review',
    'args': {'sku': 'F15', 'quantity': 50, 'unit': 'each'},
    'call': {
        'agent_id': 'agent_test',
        'call_id': 'call_synthetic_a',
        'call_type': 'web_call',
        'transcript': 'synthetic transcript must not be forwarded',
    },
}


def post(body, *, forged=False, timestamp=None):
    raw = json.dumps(body, separators=(',', ':')).encode()
    stamp = str(timestamp if timestamp is not None else time.time_ns() // 1_000_000)
    digest = hmac.digest(key, raw + stamp.encode(), 'sha256').hex()
    if forged:
        digest = '0' * 64
    return client.post(
        '/retell/v1/review', content=raw,
        headers={
            'content-type': 'application/json',
            'x-retell-signature': f'v={stamp},d={digest}',
        },
    )


assert post(payload, forged=True).status_code == 403
assert post(dict(payload, call=dict(payload['call'], agent_id='foreign'))).status_code == 403
assert post(dict(payload, name='approve')).status_code == 422
assert post(dict(payload, args=dict(payload['args'], quantity=True))).status_code == 422
assert post(dict(payload, args=dict(payload['args'], quantity=100))).status_code == 422
assert post(dict(payload, args=dict(payload['args'], unit='box'))).status_code == 422
assert post(dict(payload, call=dict(payload['call'], call_type='phone_call'))).status_code == 422
assert post(payload, timestamp=(time.time_ns() // 1_000_000) - 400_000).status_code == 403
oversize = json.dumps(dict(payload, padding='x' * 66_000)).encode()
stamp = str(time.time_ns() // 1_000_000)
sig = hmac.digest(key, oversize + stamp.encode(), 'sha256').hex()
assert client.post('/retell/v1/review', content=oversize, headers={
    'content-type': 'application/json', 'x-retell-signature': f'v={stamp},d={sig}',
}).status_code == 413
assert not seen

first = post(payload)
second = post(payload)
assert first.status_code == second.status_code == 200
assert first.json() == {'review_requested': True, 'order_placed': False, 'confirmed': False}
assert len(seen) == 2
assert seen[0] == seen[1]
assert seen[0]['action'] == 'human' and seen[0]['previous'] == 0
assert 'F15 x 50 each' in seen[0]['text']
assert 'synthetic transcript' not in repr(seen)
assert seen[0]['ticket'] == seen[1]['ticket']
assert seen[0]['event'] == seen[1]['event']
assert len(seen[0]['ticket']) == 36
assert first.json()['order_placed'] is False and first.json()['confirmed'] is False
print({
    'mode': 'synthetic in-memory only',
    'rejected_before_enqueue': 9,
    'valid_requests': 2,
    'stable_ticket_and_event': True,
    'action': 'human',
    'transcript_forwarded': False,
    'order_placed': False,
})
