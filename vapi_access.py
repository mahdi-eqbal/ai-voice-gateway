import httpx
from src.key_prompt import ask_key

def access(key):
    with httpx.Client(base_url='https://api.vapi.ai',trust_env=False,timeout=10,
                      headers={'Authorization':'Bearer '+key}) as client:
        response=client.get('/assistant',params={'limit':1})
        print('Vapi access HTTP',response.status_code)
        if response.status_code!=200 or not isinstance(response.json(),list):
            raise SystemExit('Access unverified')
        print('Assistant read verified. No call started.')

if __name__=='__main__':
    try:
        access(ask_key('Vapi private API key'))
    except Exception as exc:
        raise SystemExit(type(exc).__name__) from None
