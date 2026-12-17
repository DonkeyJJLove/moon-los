"""R21 exact projection regression; no operational data."""
import random
import unittest
import semantics

def reference(hist):
    """S2-G. Leave one target group out of all feature sets.
    Fit on the oldest 2/3, select a single predictor on the more recent 1/3.
    A separate cap bounds the quadratic screen in the interactive replay.
    """
    if len(hist)<20:
        return None
    cols={}
    for j,(_,_,tokens) in enumerate(hist):
        for token in tokens:
            cols[token]=cols.get(token,0)|(1<<j)
            if len(cols)>24:
                return None
    fit,val=semantics.split(len(hist))
    allbits=fit|val
    ranking={}
    for b,y in sorted(cols.items()):
        _,loss,p=semantics._loss(y,[(allbits,True)],fit,val)
        selected=(None,p,p,None)
        for a,x in sorted(cols.items()):
            if a==b:continue
            _,alt,yes=semantics._loss(y,[(x,True),(allbits^x,False)],fit,val)
            if round(alt,12)<round(loss,12):
                _,_,no=semantics._loss(y,[(x,False),(allbits^x,True)],fit,val)
                support=[((x&y&m).bit_count(),(x&m).bit_count()) for m in (fit,val)]
                selected=(a,yes,no,support)
                loss=alt
        ranking[b]=selected
    return ranking


class S2GRelease(unittest.TestCase):
    def test_random_profiles_exact(self):
        r=random.Random(310821)
        for i in range(1200):
            n=r.randrange(19,81); k=r.randrange(0,29)
            masks=[r.getrandbits(n) for _ in range(k)]
            if i%2:masks=[masks[j//3] for j in range(k)]
            tokens=[(j%4,f'{j}/1') for j in range(k)]
            h=[(t,(1,1,1,1),frozenset(tokens[j] for j,m in enumerate(masks) if (m>>t)&1)) for t in range(n)]
            self.assertEqual(semantics.fit_groups(h),reference(h),i)
    def test_distinct_group_identity_and_nonaliased_support(self):
        a,b,c=(0,'1/1'),(1,'2/1'),(2,'3/1')
        h=[(i,(1,1,1,1),frozenset((a,b,c)) if i%2 else frozenset()) for i in range(60)]
        g=semantics.fit_groups(h)
        self.assertEqual(g,reference(h))
        self.assertEqual(set(g),{a,b,c})
        self.assertIsNot(g[a][3],g[b][3])
        self.assertIsNot(g[b][3],g[c][3])
