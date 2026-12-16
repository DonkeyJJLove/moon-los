"""Offline protocol controls, excluded from the Windows distribution.

One fixed measurement may admit multiple actor labels. This intentionally asks
an identifiability question. Matching an external record after the lock does not
score as a detection. The caller must keep the original digest independently.
"""
from hashlib import sha256
import json
from evidence import collision_bound

ACTORS=('person','script','agent','mixed')
def digest(source):
    return sha256(json.dumps(source,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def freeze(rows,version):
    if not version or not rows:raise ValueError('version or observations')
    features=[]
    for row in rows:
        if set(row)!={'at','available','counts'}:raise ValueError('extra feature')
        if type(row['available']) is not int or type(row['at']) is not int or row['available']>row['at']:
            raise ValueError('unavailable')
        cells=tuple(row['counts'])
        if len(cells)!=4 or any(n is not None and (type(n) is not int or n<0) for n in cells):
            raise ValueError('counts')
        features.append(cells)
    # No calibrated actor classifier is available. Preserve abstention.
    locked=dict(version=version,features=digest(features),observation=digest(rows),
                prediction=[None for x in features])
    return dict(locked,sha256=digest(locked))

def verify(bundle,expected):
    if bundle.get('sha256')!=expected or digest({k:v for k,v in bundle.items() if k!='sha256'})!=expected:
        raise ValueError('predictions changed')

def link(row,records):
    """Match a unique independently witnessed result to an operation.
    The two-second tolerance is for the synthetic clock only.
    """
    required=('run','operation','object','result')
    if not all(row.get(k) for k in required) or type(row.get('at')) is not int:return None
    possible=[r for r in records if r.get('origin')=='observer2' and r.get('phase')=='verified'
              and all(r.get(k)==row[k] for k in required) and type(r.get('at')) is int
              and abs(r['at']-row['at'])<=2]
    if len(possible)!=1 or possible[0].get('actor') not in ACTORS:return None
    return possible[0]['actor']

def example(i):
    return dict(run='demo',operation='op'+str(i),object='object'+str(i//4),
                at=(i//4)*60+60,result='readback'+str(i//4))

def control():
    examples=[example(i) for i in range(96)]
    rows=[dict(at=x['at'],available=x['at']-1,counts=[i//4,0,1,0]) for i,x in enumerate(examples)]
    bundle=freeze(rows,'synthetic-v1')
    expected=bundle['sha256']
    labels=[ACTORS[i%4] for i in range(96)]
    receipts=[dict(x,actor=y,origin='observer2',phase='verified') for x,y in zip(examples,labels)]
    verify(bundle,expected)
    scores=[link(x,receipts) for x in examples]
    choices=ACTORS+(None,)
    def matrix(pred):
        return [[sum(a==y and b==v for a,b in zip(labels,pred)) for v in choices] for y in ACTORS]
    return dict(source='constructed equivalence classes',n=len(rows),classes=ACTORS,sha256=expected,
                impossible=list(collision_bound([(tuple(x['counts']),y) for x,y in zip(rows,labels)])),
                blind_abstained=bundle['prediction'].count(None),blind=matrix(bundle['prediction']),
                matched=sum(x==y for x,y in zip(scores,labels)),after=matrix(scores))

if __name__=='__main__':print(json.dumps(control()))
