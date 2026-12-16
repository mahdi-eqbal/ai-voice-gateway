"""Offline contract replay only. Never mount as an HTTP handler."""
import json
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)

class Query(Strict):
    sku: Literal['F15','F50','V20']

class Retell(Strict):
    name: Literal['search_product']
    args: Query

class Function(Strict):
    name: Literal['search_product']
    arguments: Query

class Call(Strict):
    id: str = Field(pattern=r'^[A-Za-z0-9_-]{1,96}$')
    type: Literal['function']
    function: Function

class Message(Strict):
    type: Literal['tool-calls']
    toolCallList: list[Call] = Field(min_length=1,max_length=1)

class Vapi(Strict):
    message: Message

class Product(BaseModel):
    sku: str
    name: str
    unit: Literal['each']

def replay(provider, projected, lookup):
    # Projected tool fields only. No provider metadata or caller identity.
    if provider == 'retell':
        query = Retell.model_validate(projected).args
    elif provider == 'vapi':
        call = Vapi.model_validate(projected).message.toolCallList[0]
        query = call.function.arguments
    else:
        raise ValueError('unsupported provider')
    item = Product.model_validate(lookup(query.sku))
    if item.sku != query.sku:
        raise ValueError('mismatched product')
    if provider == 'retell':
        return item.model_dump()
    return {'results':[dict(name=call.function.name,toolCallId=call.id,result=item.model_dump_json())]}

