"""Read-only fallback. Only a local unsent email is updated."""
import re
from datetime import datetime,timezone
from email import policy
from email.parser import BytesParser
from pathlib import Path
import httpx
from retell_monitor import AGENT,BASE,ask_key

def update(cid,stamp):
    if not re.fullmatch('call_[a-zA-Z0-9_-]{8,100}',cid): raise ValueError()
    path=Path('runtime/Retell-support-private.eml')
    parse=BytesParser(policy=policy.SMTP).parsebytes
    msg=parse(path.read_bytes())
    body=msg.get_body()
    marker='Workspace: Business Voice Gateway Lab'
    text=body.get_content()
    if marker not in text or 'Comparison Call ID:' in text: raise ValueError()
    body.set_content(text.replace(marker,marker+'\nComparison Call ID: '+cid+'\nDashboard web call time: '+stamp))
    data=msg.as_bytes()
    check=parse(data)
    assert cid in check.get_body().get_content() and len(list(check.iter_attachments()))==1
    assert check['To']=='support@retellai.com' and check['X-Unsent']=='1'
    path.write_bytes(data)

def main():
    key=ask_key('Retell private key - read call history only')
    r=httpx.post(BASE+'/v3/list-calls',headers={'Authorization':'Bearer '+key},
        json=dict(limit=10,filter_criteria=dict(agent=[dict(agent_id=AGENT)])),trust_env=False,timeout=10)
    print('Retell history HTTP',r.status_code)
    r.raise_for_status()
    for c in r.json()['items']:
        if c.get('agent_id')!=AGENT or c.get('call_status')!='ended' or c.get('call_type')!='web_call':continue
        stamp=datetime.fromtimestamp(c['start_timestamp']/1000,timezone.utc)
        if stamp.date().isoformat() not in ('2026-12-16','2026-12-17'):continue
        if not (40000<=c.get('duration_ms',0)<=63000):continue
        update(c['call_id'],stamp.isoformat())
        print('Comparison ID added to local draft. No email sent.')
        return
    print('No matching completed practice call.')
if __name__=='__main__':
    try: main()
    except Exception as e: raise SystemExit(type(e).__name__) from None
