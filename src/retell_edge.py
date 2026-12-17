"""One-session review-only edge. Never proxy the main Gateway."""
import asyncio
from collections import deque
import threading
import time
from pathlib import Path
import httpx
from starlette.responses import Response
from src.retell_ingress import receiver

PATH='/retell/v1/review'
RETELL_IP='100.20.5.228'

class OneReview:
    def __init__(self, push):
        self.push=push
        self.lock=threading.Lock()
        self.pending=None
        self.result=None

    def __call__(self,event):
        with self.lock:
            if self.pending is not None:
                if event != self.pending or self.result is None:
                    raise RuntimeError('review closed')
                return self.result
            self.pending=dict(event)
            self.result=self.push(event)
            return self.result

class Edge:
    def __init__(self,app,ttl=600):
        self.app=app
        self.end=time.monotonic()+ttl
        self.recent=deque()
        self.counts={}

    async def __call__(self,scope,receive,send):
        if scope['type']!='http':
            raise RuntimeError('HTTP only')
        now=time.monotonic()
        headers=scope['headers']
        ips=[v for k,v in headers if k==b'cf-connecting-ip']
        if (scope['method']!='POST' or scope['raw_path']!=PATH.encode() or
            scope['query_string'] or now>=self.end or ips!=[RETELL_IP.encode()] or
            any(k in (b'origin',b'content-encoding') for k,v in headers)):
            return await Response(status_code=404)(scope,receive,send)
        while self.recent and self.recent[0]<now-60:
            self.recent.popleft()
        if len(self.recent)>=10:
            return await Response(status_code=429)(scope,receive,send)
        self.recent.append(now)
        started=False
        async def report(msg):
            nonlocal started
            if msg['type']=='http.response.start':
                started=True
                code=msg['status']
                self.counts[code]=self.counts.get(code,0)+1
                print('Review HTTP',code,flush=True)
            await send(msg)
        try:
            async with asyncio.timeout(9):
                await self.app(scope,receive,report)
        except Exception:
            if not started:
                await Response(status_code=503)(scope,receive,send)

def build(key,agent):
    caller=Path('runtime/caller.key').read_text().strip()
    if not caller:raise RuntimeError('Gateway unavailable')
    def request(method,path,**kwargs):
        with httpx.Client(base_url='http://127.0.0.1:8765/v1/',trust_env=False,
                          timeout=3,follow_redirects=False,headers={'X-Lab-Key':caller}) as client:
            return client.request(method,path,**kwargs).raise_for_status().json()
    def lookup(sku):
        return request('GET','search_product',params={'sku':sku})
    def push(event):
        if event['action']!='human':raise ValueError('review only')
        return request('POST','turn',json=event)
    if lookup('F15')['unit']!='each':raise RuntimeError('catalog unavailable')
    return Edge(receiver(key,agent,lookup,OneReview(push)))

