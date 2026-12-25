"""Offline projected Retell tool arguments. No HTTP listener or provider credentials."""
from uuid import UUID, uuid5
from typing import Literal
from pydantic import Field
from src.provider_lookup import Strict, Query, Product

class Line(Query):
    quantity: int = Field(ge=1,le=99)
    unit: Literal['each']

class Candidate(Strict):
    name: Literal['request_rfq_review']
    args: Line

def review_event(local_session: UUID, payload: dict, lookup, provider='Retell'):
    """The trusted importer assigns a stable, single-use session per call."""
    if provider not in ('Retell','Vapi','Twilio'): raise ValueError()
    line = Candidate.model_validate(payload).args
    product = Product.model_validate(lookup(line.sku))
    if (product.sku,product.unit) != (line.sku,line.unit):
        raise ValueError('catalog mismatch')
    return dict(ticket=str(local_session), event=str(uuid5(local_session,provider.lower()+'-review-v1')),
                previous=0, action='human',
                text=f'Unconfirmed {provider} readback: {line.sku} x {line.quantity} {line.unit}')

