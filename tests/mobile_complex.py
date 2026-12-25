from src.mobile_review import project,candidate
from itertools import permutations
items={'F15':'filter 15','F50':'filter 50','V20':'valve 20'}
def line(k,q):return dict(sku=k,quantity=q,unit='each')
def back(k,q):return ('assistant',f'You want {q} units of {items[k]}. Is that correct?')
def u(t):return ('user',t)
yes=u('Yes')
count=0
def check(seq,expected):
    global count
    assert project(seq)==expected,(seq,project(seq),expected)
    assert candidate(seq)==(expected if isinstance(expected,dict) else None)
    count+=1
for old,new in permutations(items,2):
    for q in (1,2,50,99):
        a,b=items[old],items[new]
        start=[u(f'15 units of {a}'),back(old,15)]
        end=[back(new,q),yes]
        for change in (f'Change the model to {b} and the quantity to {q}',f'Change quantity to {q} units and model to {b}',f'Make it {q} units of {b}'):
            seq=start+[u(change)]
            check(seq+end,line(new,q))
            check(seq+[back(old,q),yes],'unverified')
            check(seq+[back(new,15),yes],'unverified')
            check(seq+[yes],'unverified')
        multi=start+[u(f'Add {q} units of {b}')]
        check(multi+end,'multiple')
        check(multi+[back(old,15),yes],'multiple')
        check(multi+[u(f'{q} units of {b}')]+end,'multiple')
        check(multi+[u(f'Only {q} units of {b}')]+end,line(new,q))
        check([u(f'15 units of {a} and {q} units of {b}')]+end,'multiple')
        amb=start+[u('Change one to fifty')]
        check(amb+[back(old,50),yes],'ambiguous')
        check(amb+[u('Change the quantity to 50'),back(old,50),yes],line(old,50))
        check(amb+[u(f'Change the model to {b}'),back(new,15),yes],line(new,15))
        for phrase in ('cancel','forget it','do not submit','never mind','stop'):
            check(start+[yes,u(phrase),u(f'{q} units of {b}')]+end,'cancelled')
        check(start+[yes,u('human operator')]+end,'handoff')
print('PASS complex synthetic cases',count)
