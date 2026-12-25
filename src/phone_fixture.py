"""Local simulation only. No phone numbers, HTTP ingress, dialler or provider."""
import hashlib
import os
from uuid import UUID, uuid5


def finish(db, call, outcome, audio=b''):
    """Consume one simulated final disposition atomically with its fallback."""
    if not isinstance(call, UUID) or outcome not in (
        'answered', 'caller_cancelled', 'no_answer', 'busy', 'transfer_failed'
    ):
        raise ValueError('unsupported fixture')
    if os.getenv('INTAKE', 'on') != 'on':
        raise ValueError('intake paused')
    if not isinstance(audio, bytes) or len(audio)>384044 or (
        audio and outcome in ('answered','caller_cancelled')
    ):
        raise ValueError('invalid fixture recording')
    from gateway import Turn, apply_turn
    from voicemail import enqueue_in
    route = {'answered':'simulated_answer','caller_cancelled':'cancelled'}.get(
        outcome, 'voicemail' if audio else 'callback')
    event = uuid5(call,'fenmere.synthetic.phone.v1')
    ticket = (uuid5(event,'voicemail.v1') if audio else
              event if route=='callback' else None)
    signature = hashlib.sha256(audio).hexdigest()
    with db.transaction():
        saved=db.execute("""insert into phone_fixture_v1(call_id,outcome,media_digest,route,ticket)
            values(%s,%s,%s,%s,%s) on conflict do nothing returning call_id""",
            (call,outcome,signature,route,ticket)).fetchone()
        if not saved:
            prior=db.execute("""select outcome,media_digest,route,ticket from phone_fixture_v1
                where call_id=%s""",(call,)).fetchone()
            if prior!=(outcome,signature,route,ticket):
                raise ValueError('conflicting final disposition')
        elif route=='voicemail':
            enqueue_in(db,event,audio)
        elif route=='callback':
            apply_turn(Turn(ticket=ticket,event=event,previous=0,action='human',
                            text='Synthetic phone fallback'), 'caller',db)
    return dict(route=route,ticket=ticket,event=event)
