"""R26.043. Pure Python. Log probabilities, natural logarithms, lower rank wins."""
from collections import Counter, defaultdict
from math import log
from heapq import nsmallest

def fit(data,stop=800):
    counts=defaultdict(Counter)
    last={}
    vocab={}
    for e,o in data[:stop]:
        vocab.setdefault(e,len(vocab))
        if o in last: counts[last[o]][e]+=1
        last[o]=e
    assert list(vocab)==list(range(len(vocab)))
    return {i:dict(counts[i]) for i in vocab}

def masked(data,start=1400,width=1):
    return [None if (i-2)%5<width else data[i] for i in range(start,start+600)]

def stream(view,width):
    # Expose only a 65-row window, after up to 32 following positions arrived.
    for i in range(2,len(view),5):
        sides={}
        for j in range(max(0,i-32),min(len(view),i+33)):
            row=view[j]
            if row is None or row[1]<0:continue
            e,o=row
            left,right=sides.setdefault(o,([],[]))
            (left if j<i else right).append(j)
        candidates=[]
        for o,(l,r) in sides.items():
            if l and r:
                candidates.append((o,view[l[-1]][0],view[r[0]][0],r[0]-l[-1]))
        yield sorted(candidates,key=lambda v:v[3])[:8]

class Model:
    def __init__(self,counts,mode='sparse',scale=None):
        self.scale=scale
        self.version=0
        self.mode=mode
        self.replace(counts)
    def replace(self,counts):
        self.version+=1
        self.cache={}
        self.two={}
        self.edges={}
        self.left={}
        self.edge_count=sum(map(len,counts.values()))
        self.n=len(counts)
        self.r=range(self.n)
        self.ops=Counter()
        self.tot=[sum(row.values()) for row in counts.values()]
        add=.5*(self.n+1)
        self.base=[log(.5/(c+add)) for c in self.tot]+[log(.5/add)]
        self.prob=[{e:log((n+.5)/(self.tot[i]+add)) for e,n in row.items()} for i,row in counts.items()]+[{}]
        if self.scale:
            self.base=[round(a*self.scale) for a in self.base]
            self.prob=[{e:round(p*self.scale) for e,p in row.items()} for row in self.prob]
        if self.mode=='sparse':
            self.low=sorted(self.r,key=self.tot.__getitem__)
            self.pred=[set() for _ in self.r]+[set()]
            for a,row in counts.items():
                for x in row:self.pred[x].add(a)

    def idx(self,a):return min(a,self.n)
    def lp(self,a,b):return self.prob[a].get(b,self.base[a])

    def single(self,a,b):
        key=(a,b)
        hit=self.cache.get(key)
        if hit is not None:return hit
        if self.mode=='sparse':
            cand=self.pred[b].union(self.prob[a])
            required=len(cand)+2
            for x in self.low:
                cand.add(x)
                if len(cand)==required:break
        else:cand=self.r
        self.ops['single_build']+=len(cand)
        res=nsmallest(2, ( (-(self.lp(a,x)+self.lp(x,b)),x) for x in cand ))
        self.cache[key]=res
        return res

    def double(self,a,b):
        key=(a,b)
        hit=self.two.get(key)
        if hit is not None:return hit
        # Prefixes for y are grouped by their common final edge.
        if self.mode=='sparse':
            intercept=self.base[a]
            if intercept not in self.edges:
                # All observed middle edges under default first and last transitions.
                best=nsmallest(2, ( (-(intercept+w+self.base[y]),x,y)
                              for x in self.r for y,w in self.prob[x].items()))
                self.ops['edge_build']+=self.edge_count
                self.edges[intercept]=[y for _,_,y in best]
            if a not in self.left:
                ys=set(self.low[:2]) # no middle or last transition counted
                ys.update(self.edges[intercept])
                for x in self.prob[a]:
                    ys.update(self.prob[x])
                    self.ops['successor_visits']+=len(self.prob[x])
                self.left[a]=ys
            tail=self.left[a].union(self.pred[b])
        else:tail=self.r
        def all_paths():
            for y in tail:
                val=self.lp(y,b)
                for neg,x in self.single(a,y):
                    yield (neg-val,x,y)
        res=nsmallest(2,all_paths())
        self.ops['double_build']+=min(2,self.n)*len(tail)
        self.two[key]=res
        return res

    def query(self,cs,width=1):
        pool=[[],[]]
        for j,(o,a,b,d) in enumerate(cs):
            a,b=self.idx(a),self.idx(b)
            start=-self.lp(a,b)
            offsets=(start,start-(round(log(d)*self.scale) if self.scale else log(d)))
            if self.mode=='full':
                assert width==1
                choices=[(-(self.lp(a,x)+self.lp(x,b)),x) for x in self.r]
            else:
                choices=self.single(a,b) if width==1 else self.double(a,b)
            self.ops['rank']+=2*len(choices)
            for k,off in enumerate(offsets):
                # min on (-score,j,x[,y],object) implements the original tie-break.
                pool[k].extend((z[0]-off,j,*z[1:],o) for z in choices)
        return tuple(nsmallest(2,p) for p in pool)

def truth(rows,i,width):
    chunk=rows[i:i+width]
    return (tuple(e for e,o in chunk),chunk[0][1]) if len(set(o for e,o in chunk))==1 else None
def result(top):
    if not top:return None
    return top[0][2:-1],top[0][-1]
def confident(top,scale=1):
    return bool(top) and (len(top)==1 or top[1][0]-top[0][0]>=log(3)*scale)
