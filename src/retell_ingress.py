"""Private ASGI receiver for the wrapped Retell custom function contract."""
import hmac
import re
import time
from uuid import uuid5, NAMESPACE_URL
from fastapi import FastAPI, Request, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from typing import Literal
from src.retell_review import Candidate, review_event

class Call(BaseModel):
    model_config = ConfigDict(strict=True,extra='ignore')
    call_id: str = Field(pattern=r'^[A-Za-z0-9_-]{1,128}$')
    agent_id: str
    call_type: Literal['web_call']

class Wrapped(Candidate):
    call: Call

class Inbound(Call):
    call_type: Literal['phone_call']
    direction: Literal['inbound']
    to_number: str = Field(pattern=r'^\+[1-9][0-9]{6,14}$')

class PhoneReview(Candidate):
    call: Inbound

def receiver(key: bytes, agent: str, lookup, enqueue, *, inbound_number=None):
    if inbound_number is not None and not re.fullmatch(r'\+[1-9][0-9]{6,14}',inbound_number):
        raise ValueError('invalid inbound destination')
    envelope=PhoneReview if inbound_number else Wrapped
    if len(key)<16 or not agent:
        raise ValueError('missing integration configuration')
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)

    @app.post('/retell/v1/review')
    async def review(req:Request):
        if req.headers.get('content-type','').split(';')[0].strip()!='application/json':
            raise HTTPException(415)
        sig=req.headers.getlist('x-retell-signature')
        m=re.fullmatch(r'v=([0-9]{13}),d=([0-9a-f]{64})',sig[0]) if len(sig)==1 else None
        if not m or abs(time.time_ns()//1000000-int(m[1]))>300000:
            raise HTTPException(403)
        raw=bytearray()
        async for part in req.stream():
            if len(raw)+len(part)>65536:
                raise HTTPException(413)
            raw.extend(part)
        expected=hmac.digest(key,raw+m[1].encode(),'sha256').hex()
        if not hmac.compare_digest(expected,m[2]):
            raise HTTPException(403)
        try:
            event=envelope.model_validate_json(bytes(raw))
        except ValidationError:
            raise HTTPException(422,'invalid review request') from None
        if event.call.agent_id!=agent:
            raise HTTPException(403)
        if inbound_number and event.call.to_number!=inbound_number:
            raise HTTPException(403)
        scope='phone:v1' if inbound_number else 'v1'
        session=uuid5(NAMESPACE_URL,f'urn:bvg:retell:{scope}:{agent}:{event.call.call_id}')
        projected=event.model_dump(exclude={'call'})
        try:
            draft=await run_in_threadpool(review_event,session,projected,lookup)
            result=await run_in_threadpool(enqueue,draft)
        except Exception:
            raise HTTPException(503,'review unavailable') from None
        if result.get('ticket')!=str(session) or result.get('status')!='callback':
            raise HTTPException(502,'review not acknowledged')
        return {'review_requested':True,'order_placed':False,'confirmed':False}
    return app
