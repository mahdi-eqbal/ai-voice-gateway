"""Read-only receipt audit failure tests. No network or database credentials."""
from unittest.mock import patch,MagicMock
from uuid import uuid4
from receipt_audit import check
from src.mobile_ticket import resolve
sid=uuid4()
line=dict(sku='V20',quantity=2,unit='each')
a=dict(ticket=str(sid),status='approved_fixture',fields=dict(line,intent='RFQ',date=None,catalog=1))
events=[(x,a) for x in ('human','edit','confirm','verify','approve')]
def rows(data):
    m=MagicMock()
    m.fetchall.return_value=data
    m.fetchone.return_value=data[0] if data else None
    return m
def exercise(receipt,cases,timeline,expected):
    with patch('receipt_audit.lab.connect') as gateway,patch('receipt_audit.psycopg.connect') as sandbox,patch('receipt_audit.resolve',return_value=(sid,line,'synthetic')),patch('receipt_audit.hashlib.sha256') as sha:
        sha.return_value.hexdigest.return_value='digest'
        gateway.return_value.__enter__.return_value.execute.side_effect=[None,rows(events),rows(receipt)]
        sandbox.return_value.__enter__.return_value.execute.side_effect=[None,rows(cases),rows(timeline),rows([(False,)])]
        try: state=check(sid.hex[:10])['state']
        except ValueError as exc:state=str(exc)
        assert state==expected,(state,expected)
ok=[('digest','case')]
hit=[('case','hold')]
once=[('intake',)]
exercise(ok,hit,once,'verified_hold')
exercise([],[],[],'inspect_gateway')
exercise([('digest',None)],hit,once,'unknown_receipt_no_retry')
exercise([('bad','case')],hit,once,'digest mismatch')
exercise(ok,[],once,'case mismatch')
exercise(ok,hit*2,once,'case mismatch')
exercise(ok,hit,once*2,'inspect timeline')
for count in (0,2):
    db=MagicMock()
    db.execute.return_value=rows([('fake',)]*count)
    try:resolve(db,sid.hex[:10])
    except ValueError:pass
    else:raise AssertionError()
print('PASS 9 receipt checks')
