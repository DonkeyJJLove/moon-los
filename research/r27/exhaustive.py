"""Independent exhaustive integer reference. No use of sparse candidate sets."""
from heapq import nsmallest
from math import log
SCALE=10**12
class Exhaustive:
    def __init__(self,counts):
        self.n=len(counts);n=self.n
        self.scores=tuple(tuple(round(log((counts.get(i,{}).get(j,0)+.5)/(sum(counts.get(i,{}).values())+.5*(n+1)))*SCALE) for j in range(n+1)) for i in range(n+1))
        self.cache={}
    def local(self,a,b,width):
        key=(a,b,width)
        if key not in self.cache:
            s=self.scores;n=self.n
            if width==1:rank=((-(s[a][x]+s[x][b]),x) for x in range(n))
            else:rank=((-(s[a][x]+s[x][y]+s[y][b]),x,y) for x in range(n) for y in range(n))
            self.cache[key]=nsmallest(2,rank)
        return self.cache[key]
    def query(self,cs,width):
        # Per-object top two are enough even for the full exhaustive objective;
        # adding a common integer offset preserves both score and lexical path order.
        pools=[[],[]]
        for j,(o,a,b,d) in enumerate(cs):
            a=min(a,self.n);b=min(b,self.n)
            offset=-self.scores[a][b];pen=round(log(d)*SCALE)
            for v in self.local(a,b,width):
                pools[0].append((v[0]-offset,j,*v[1:],o))
                pools[1].append((v[0]-offset+pen,j,*v[1:],o))
        return tuple(nsmallest(2,p) for p in pools)
