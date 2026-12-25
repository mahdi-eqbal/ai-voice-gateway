from datetime import datetime
from urllib.parse import urlsplit
from pathlib import Path
import uuid,json,re,httpx
from src.key_prompt import ask_key

def shape(s):
    try:
        uuid.UUID(s)
        return 'uuid'
    except ValueError:
        return 'transport' if s=='transport' else 'other'

def inspect_call(obj):
    u=urlsplit(obj['transport'].get('websocketCallUrl',''))
    host=u.hostname or ''
    return dict(host=host if re.fullmatch(r'[a-z0-9.-]+\.vapi\.ai',host) else 'unknown',
        wss=u.scheme=='wss',port=u.port,query=bool(u.query),
        path=[shape(x) for x in u.path.split('/') if x],id=shape(obj['id']),
        status=obj.get('status'),reason=obj.get('endedReason'),cost=obj.get('cost'))

def main():
    t=max(p.stat().st_ctime for p in Path('runtime').glob('vapi-*.lock'))
    key=ask_key('Vapi private key - read only')
    r=httpx.get('https://api.vapi.ai/call',params=dict(limit=10),
        headers={'Authorization':'Bearer '+key},timeout=12,trust_env=False)
    print('Read HTTP',r.status_code)
    r.raise_for_status()
    rows=[o for o in r.json() if (o.get('transport') or {}).get('provider')=='vapi.websocket'
          and abs(datetime.fromisoformat(o['createdAt'].replace('Z','+00:00')).timestamp()-t)<180]
    if len(rows)!=1: raise SystemExit('Matching calls: '+str(len(rows)))
    obj=rows[0]
    report=inspect_call(obj)
    if report['id']=='uuid' and report['status']=='ended':
        detail=httpx.get('https://api.vapi.ai/call/'+str(uuid.UUID(obj['id'])),
            headers={'Authorization':'Bearer '+key},timeout=12,trust_env=False)
        report['detail_http']=detail.status_code
        if detail.status_code==200:
            from vapi_synthetic import accept
            from retell_monitor import mismatches
            data=detail.json()
            turns=[]
            for m in ((data.get('artifact') or {}).get('messages') or data.get('messages') or []):
                if m.get('role') in ('user','bot','assistant') and isinstance(m.get('message'),str) and m['message'].strip():
                    accept(turns,dict(type='transcript',transcriptType='final',
                        role='user' if m['role']=='user' else 'assistant',transcript=m['message']))
            report['checks']=mismatches(turns) if turns else ['no_messages']
    for k in ('status','reason'):
        if not re.fullmatch('[a-zA-Z0-9._-]{1,80}',str(report[k])): report[k]='unknown'
    if not isinstance(report['cost'],(float,int)): report['cost']=None
    print(report)
    Path('runtime/vapi-diagnostic.json').write_text(json.dumps(report))
if __name__=='__main__':
    try: main()
    except Exception as e: raise SystemExit(type(e).__name__) from None
