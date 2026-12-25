from datetime import datetime
import json,re,httpx
from pathlib import Path
from src.key_prompt import ask_key

def report(rows):
    matches=[r for r in rows if (r.get('transport') or {}).get('provider')=='vapi.websocket'
             and (r.get('assistant') or {}).get('firstMessage')=='Hi, I am an AI assistant for a practice quote. What product do you need?']
    if len(matches)!=1: raise SystemExit('Unique mobile call unavailable')
    row=matches[0]
    reason=row.get('endedReason') or 'unknown'
    if not re.fullmatch('[a-zA-Z0-9._-]{1,90}',reason): reason='unknown'
    elapsed=None
    if row.get('startedAt') and row.get('endedAt'):
        elapsed=round((datetime.fromisoformat(row['endedAt'])-datetime.fromisoformat(row['startedAt'])).total_seconds(),2)
    return dict(reason=reason,seconds=elapsed,cost=row.get('cost') if type(row.get('cost')) in (int,float) else None)

if __name__=='__main__':
    try:
        key=ask_key('Vapi mobile - read only')
        r=httpx.get('https://api.vapi.ai/call',params=dict(limit=10,createdAtGt='2026-12-17T12:32:24Z',createdAtLt='2026-12-17T12:54:00Z'),headers={'Authorization':'Bearer '+key},timeout=12,trust_env=False)
        print('Read HTTP',r.status_code)
        data=report(r.raise_for_status().json())
        print(data)
        Path('runtime/mobile-result.json').write_text(json.dumps(data))
    except Exception as exc: raise SystemExit(type(exc).__name__) from None
