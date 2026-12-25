from retell_monitor import BASE, diagnostic, ask_key
from datetime import datetime, timezone
from pathlib import Path
import ipaddress, httpx, json

def check():
    key=ask_key("Retell private API key - support diagnostic only")
    if not key: return
    report={}
    with httpx.Client(timeout=12,trust_env=False,follow_redirects=False) as api:
        try:
            ip=ipaddress.ip_address(api.get("https://api.ipify.org").raise_for_status().text.strip())
            if ip.is_global: report['ip']=str(ip)
        except Exception: pass
        for mode in ('control','authenticated'):
            headers={} if mode=='control' else {'Authorization':'Bearer '+key}
            row=report[mode]={'utc':datetime.now(timezone.utc).isoformat()}
            try:
                api.cookies.clear()
                r=api.post(BASE+'/v3/list-calls',headers=headers,json={})
                row.update(status=r.status_code,headers={k:v for k,v in diagnostic(r).items() if key not in v and len(v)<180})
                print(mode,r.status_code)
            except Exception as e: row['error']=type(e).__name__
    Path('runtime/retell-check-private.json').write_text(json.dumps(report))
    print("Diagnostic complete. No call started.")
if __name__=='__main__': check()
