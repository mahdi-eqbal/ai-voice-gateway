import json
from pathlib import Path
scenarios=[('low',200,2,.50,4,3,18,150,.04),('base',900,3,.75,6,2.5,24,300,.08),('high',2200,4,.85,8,2,28,600,.12)]
def estimate(row,realization=1,extra_minutes=0):
    name,n,d,p,m,r,w,f,v=row
    assisted=p*r+(1-p)*(m+1)
    capacity=(m-assisted)*w/60
    net=capacity*realization-(d+extra_minutes)*v
    return dict(case=name,realization=realization,extra_minutes=extra_minutes,
                capacity_gbp=round(n*capacity,2),net_gbp=round(n*net-f,2),
                break_even=int(-(-f//net)) if net>0 else None)
if __name__=='__main__':
    rows=[estimate(r,k,d) for r in scenarios for k,d in [(1,0),(.5,0),(.5,1)]]
    print(json.dumps(rows,indent=2))
