"""Finite English RFQ dialogue. Never issues an approval or account assertion."""
import re
from src.voice import catalog,numbers
sku_by_name={v:k for k,v in catalog.items()}
quantity={v:k for k,v in numbers.items()}
def advance(old,heard):
    slots=dict(old.get('slots',{}))
    intent='collect'
    if heard=='cancel':
        return {},'cancelled','Request cancelled. No callback or order will be created.'
    if heard=='human':
        return {},'callback','I will stop here. A desk callback is requested.'
    if heard in ('quote filter','quote valve','start again'):
        slots={}
    elif heard in ('yes','no'):
        if heard=='yes' and old.get('phase')=='readback':
            return slots,'review','Thank you. A person must review this request. No order has been placed.'
        if heard=='no' and old.get('phase')=='readback':
            return slots,'correct','What should I change? Say change product to, or change quantity to.'
        return slots,'retry','Please give the product and quantity before confirming.'
    elif (m:=re.fullmatch(r'(?:quote |change product to )?(filter fifteen|filter fifty|valve twenty)(?: (one|two|fifteen|fifty) each)?',heard)):
        if heard.startswith('quote '):slots={}
        slots['sku']=sku_by_name[m[1]]
        if m[2]:slots.update(quantity=quantity[m[2]],unit='each')
    elif (m:=re.fullmatch(r'(change quantity to )?(one|two|fifteen|fifty)( each)?',heard)):
        if not m[3] and not (m[1] and slots.get('unit')=='each'):
            return slots,'retry','Please repeat the number and the unit each.'
        slots.update(quantity=quantity[m[2]],unit='each')
    else:
        return slots,'retry','I could not verify that. Repeat the product or quantity, or say human.'
    if not slots.get('sku'):
        return slots,'product','Which product? Filter fifteen, filter fifty, or valve twenty?'
    name=catalog[slots['sku']]
    if not slots.get('quantity'):
        return slots,'quantity',f'How many {name} units? Say the number followed by each.'
    q=slots['quantity']
    return slots,'readback',f'Quotation request for {name}. Quantity {q} each. No date specified. Say yes for desk review or correct a field.'

def project(state,heard):
    slots,phase,prompt=advance(state,heard)
    if phase=='retry' and state.get('phase')=='retry':
        phase,prompt='callback','I am unable to match that. The desk will need to help.'
    state.update(slots=slots,phase=phase,prompt=prompt)
    if phase in ('readback','review'):
        return f"quote {slots['sku']} {slots['quantity']} each"
    return ''
