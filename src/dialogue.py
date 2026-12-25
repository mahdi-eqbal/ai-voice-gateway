"""Finite English RFQ dialogue. Never issues an approval or account assertion."""
import re
from src.voice import catalog,numbers
sku_by_name={v:k for k,v in catalog.items()}
quantity={v:k for k,v in numbers.items()}
holds={'catalog_unverified':'product','quantity_unverified':'quantity'}
def guided_turn(old,phrase):
    phase=old.get('phase','model')
    slots=dict(old.get('slots',{}))
    if phrase in ('cancel','human'):
        return advance({},phrase)
    if phrase in ('no','start again'):
        return {},'model','Start again. Say filter fifteen, filter fifty or valve twenty.'
    if phase=='model':
        name=(phrase or '').removeprefix('quote ')
        if name in sku_by_name:
            return {'sku':sku_by_name[name]},'count',f'I heard {name}. Say the quantity with each, or say no to restart.'
        return {},'model','Please say filter fifteen, filter fifty or valve twenty.'
    if phase=='count':
        amount=(phrase or '').removeprefix('change quantity to ').removesuffix(' each')
        if amount in quantity:
            slots.update(quantity=quantity[amount],unit='each')
            name=catalog[slots['sku']]
            return slots,'check',f'{name}, {amount} each. Say yes if both are correct or no to restart.'
        return slots,'count','Please repeat the quantity, for example fifty each.'
    if phase=='check' and phrase=='yes':
        return slots,'review','Check both details on screen before sending for human review.'
    return slots,'check',f"{catalog[slots['sku']]}, {slots['quantity']} each. Say yes or no."

def advance(old,heard,reason=''):
    if reason=='quantity_unverified':
        return {},'callback','I could not verify the quantity. A person needs to check it.'
    if reason=='catalog_unverified':
        return {},'callback','I could not verify the product. A person needs to check it.'
    slots=dict(old.get('slots',{}))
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
        return {},'retry','I could not verify that. Repeat the product and quantity, or say human.'
    if not slots.get('sku'):
        return slots,'product','Which product? Filter fifteen, filter fifty, or valve twenty?'
    name=catalog[slots['sku']]
    if not slots.get('quantity'):
        return slots,'quantity',f'How many {name} units? Say the number followed by each.'
    q=slots['quantity']
    return slots,'readback',f'Quotation request for {name}. Quantity {q} each. No date specified. Say yes for desk review or correct a field.'

def project(state,heard,reason=''):
    slots,phase,prompt=advance(state,heard,reason)
    if phase=='retry' and state.get('phase')=='retry':
        phase,prompt='callback','I am unable to match that. The desk will need to help.'
    state.update(slots=slots,phase=phase,prompt=prompt)
    if phase in ('readback','review'):
        return f"quote {slots['sku']} {slots['quantity']} each"
    return ''
