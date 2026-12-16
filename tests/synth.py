from src.voice import speak
from concurrent.futures import ThreadPoolExecutor
def check(i):
    raw=speak('quote filter fifteen two each',[b'en-us',b'en',b'en-gb-scotland'][i%3])
    assert raw.startswith(b'RIFF') and 32000<len(raw)<384044
    return len(raw)
with ThreadPoolExecutor(4) as pool:
    results=list(pool.map(check,range(300)))
print('PASS',len(results),'synchronous syntheses from four callers',min(results),max(results))
