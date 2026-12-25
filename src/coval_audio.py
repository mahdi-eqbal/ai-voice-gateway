"""Transport only. The caller owns both authenticated async sessions."""
import asyncio

async def bridge(coval, vapi, timeout=60):
    async def inbound():
        async for pcm in coval.receive_audio():
            if not isinstance(pcm,bytes) or len(pcm)%2:
                raise ValueError("invalid PCM")
            if pcm:
                await vapi.send(pcm)

    async def outbound():
        async for event in vapi:
            if isinstance(event,str):
                continue
            if len(event)%2:
                raise ValueError("invalid PCM")
            for offset in range(0,len(event),640):
                if not await coval.send_audio(event[offset:offset+640]):
                    return

    tasks=[asyncio.create_task(fn()) for fn in (inbound,outbound)]
    try:
        done,_=await asyncio.wait(tasks,timeout=min(timeout,60),return_when=asyncio.FIRST_COMPLETED)
        if not done:
            raise TimeoutError("voice test expired")
        for task in done:
            task.result()
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)
