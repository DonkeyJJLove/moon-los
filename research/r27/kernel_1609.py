"""Zamrożony rdzeń 16.0.9 z a4a0a6e. Wzorzec kosztu, wyłącznie badawczo."""
from collections import OrderedDict, Counter
from heapq import nsmallest
from math import log
from reconstruction27 import canonical, integer, SCALE, MAX_CONTEXTS

class SparseKernel:
    """Immutable model snapshot; bounded LRU of endpoint/width results.
    Precompute the middle-edge ordering once: the first-edge default is
    an additive constant, therefore it cannot alter the ranking.
    """
    def __init__(self, counts, cache_limit=4096):
        if not integer(cache_limit) or cache_limit>8192: raise ValueError('cache limit')
        c=canonical(counts)
        self.n=len(c);self.r=range(self.n);self.cache_limit=cache_limit
        self.ops=Counter();self.cache=OrderedDict()
        add=.5*(self.n+1)
        totals=[sum(c[i].values()) for i in self.r]
        self.base=[round(log(.5/(t+add))*SCALE) for t in totals]+[round(log(.5/add)*SCALE)]
        self.prob=[{e:round(log((v+.5)/(totals[i]+add))*SCALE) for e,v in c[i].items()} for i in self.r]+[{}]
        self.low=sorted(self.r,key=lambda i:(-self.base[i],i))
        self.pred=[set() for _ in range(self.n+1)]
        for a,row in enumerate(self.prob):
            for x in row:self.pred[x].add(a)
        self.middle=None
    def lp(self,a,b):return self.prob[a].get(b,self.base[a])
    def local(self,a,b,width):
        key=(a,b,width)
        if key in self.cache:
            self.ops['cache_hits']+=1
            self.cache.move_to_end(key)
            return self.cache[key]
        if width==1:
            cand=self.pred[b].union(self.prob[a]);required=len(cand)+2
            for x in self.low:
                cand.add(x)
                if len(cand)==required:break
            self.ops['single_candidates']+=len(cand)
            res=tuple(nsmallest(2, ((-(self.lp(a,x)+self.lp(x,b)),x) for x in cand)))
        else:
            if self.middle is None:
                # The default first edge is common to all candidates.
                self.middle=tuple(y for _,_,y in nsmallest(2, ((-(w+self.base[y]),x,y)
                                     for x in self.r for y,w in self.prob[x].items())))
                self.ops['middle_edge_visits']+=sum(map(len,self.prob))
            tail=set(self.low[:2]).union(self.middle,self.pred[b])
            for x in self.prob[a]:
                tail.update(self.prob[x]);self.ops['successor_visits']+=len(self.prob[x])
            self.ops['double_candidates']+=min(2,self.n)*len(tail)
            res=tuple(nsmallest(2,((neg-self.lp(y,b),x,y)
                     for y in tail for neg,x in self.local(a,y,1))))
        if self.cache_limit:
            self.cache[key]=res
            while len(self.cache)>self.cache_limit:self.cache.popitem(last=False)
        return res
    def query(self,contexts,width):
        if type(width) is not int or width not in (1,2):raise ValueError('width')
        if len(contexts)>MAX_CONTEXTS:raise ValueError('context limit')
        pools=[[],[]]
        for j,(o,a,b,d) in enumerate(contexts):
            if not all(integer(v) for v in (o,a,b,d)) or d==0:raise ValueError('context')
            a,b=min(a,self.n),min(b,self.n)
            off=-self.lp(a,b);pen=round(log(d)*SCALE)
            for z in self.local(a,b,width):
                pools[0].append((z[0]-off,j,*z[1:],o))
                pools[1].append((z[0]-off+pen,j,*z[1:],o))
        return tuple(tuple(nsmallest(2,p)) for p in pools)
