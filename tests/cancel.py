from check import *
s=api('turn',evt('quote F15 2 each'))
mid=api('audio?dialog=true',speak('cancel',b'en-029'))['media']
e=evt(state=s,media=mid)
s=api('turn',e)
assert s['status']=='cancelled' and s['owner'] is None and s['fields'] is None
assert api('turn',e)==s
api('turn',evt('quote F50 1 each','edit',s),'desk',409)
api('turn',evt('yes','confirm',s),expected=409)
api('turn',evt('','human',s),expected=409)
print('PASS terminal cancellation, no callback owner, replay stable, edits and confirmation denied')
