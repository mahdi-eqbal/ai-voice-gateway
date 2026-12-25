"""Opt-in synthetic Gateway exercise. No Vapi connection."""
import sys,uuid
from src.mobile_ticket import save_receipt
from src.mobile_review import candidate
from retell_monitor import deliver_review
if sys.argv[1:]!=['--exercise'] or not __debug__: raise SystemExit('Explicit exercise required')
sid=uuid.uuid5(uuid.NAMESPACE_URL,'urn:bvg:synthetic:mobile-valve:1')
line=candidate([('user','I want fifteen units of valve twenty'),
                ('assistant','You want fifteen units of valve twenty. Is that correct?'),
                ('user','Actually, make it two units.'),
                ('assistant','You want two units of valve twenty. Is that correct?'),
                ('user','Yes, correct.')])
assert line==dict(sku='V20',quantity=2,unit='each')
payload=dict(name='request_rfq_review',args=line)
assert deliver_review(sid,payload,'Vapi')==deliver_review(sid,payload,'Vapi')
save_receipt(sid,line,'synthetic')
print(sid.hex[:10])
