"""Local sandbox receipts. Never infer an approval from the short reference."""
import json
import re
from pathlib import Path
from uuid import UUID

def save_receipt(session,line,origin='mobile'):
    path=Path('runtime/mobile-receipts')
    path.mkdir(exist_ok=True)
    record=dict(ticket=str(session),origin=origin,line=line)
    target=path/(session.hex+'.json')
    try:
        with target.open('x') as out:
            json.dump(record,out)
    except FileExistsError:
        if json.loads(target.read_text())!=record:
            raise ValueError('conflicting receipt')

def resolve(db,ref):
    if not re.fullmatch('[a-f0-9]{10}',ref):
        raise ValueError('invalid reference')
    rows=db.execute("""select ticket,result,created from events_v1
        where rev=1 and left(replace(ticket::text,'-',''),10)=%s limit 2""",(ref,)).fetchall()
    if len(rows)!=1: raise ValueError('missing or ambiguous reference')
    sid,initial,created=rows[0]
    path=Path('runtime/mobile-receipts')/(sid.hex+'.json')
    if ref=='f8ebf14ee7':
        proof=json.loads(Path('evidence/mobile-f8ebf14ee7.json').read_text())
        if sid!=UUID('f8ebf14e-e7f0-55ef-b7f9-67ddc4c49505') or created.isoformat()!=proof['created']:
            raise ValueError('original ticket mismatch')
        origin='mobile'
        line={k:proof[k] for k in ('sku','quantity','unit')}
    else:
        proof=json.loads(path.read_text())
        if proof['ticket']!=str(sid): raise ValueError('receipt mismatch')
        origin,line=proof['origin'],proof['line']
    if origin not in ('mobile','synthetic') or line['sku'] not in ('F15','F50','V20') or line['unit']!='each' or type(line['quantity'])!=int or not 1<=line['quantity']<=99:
        raise ValueError('unsupported receipt')
    if initial['status']!='callback' or initial['source']!=f"Unconfirmed Vapi readback: {line['sku']} x {line['quantity']} each":
        raise ValueError('source mismatch')
    return sid,line,origin
