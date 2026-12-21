"""R27: bounded retrospective TOP-2 reconstruction, never attribution or authority.

The objective is quantized per-edge log score (binary64, scale 10**12).
Sparse elimination is exact within this objective; input metadata is not
authenticated. Use GuardedKernel at integration boundaries.
"""
from collections import OrderedDict, Counter
from dataclasses import dataclass
from hashlib import sha256
from heapq import nsmallest
from json import dumps
from math import log
from threading import RLock
from uuid import uuid4

KERNEL_VERSION = "R27.008-K2"
SCALE=10**12
MAX_COUNT=10**15
MAX_VOCAB=512
MAX_CONTEXTS=64
MAX_INT=2**63-1
ARITH='binary64-ln-round-per-edge-int-v1-scale-1000000000000'

def integer(x): return type(x) is int and 0<=x<=MAX_INT

def canonical(counts):
    if type(counts) is not dict or not 1<=len(counts)<=MAX_VOCAB or any(not integer(k) for k in counts):
        raise ValueError('invalid rows')
    n=len(counts)
    if set(counts)!=set(range(n)): raise ValueError('non-contiguous vocabulary')
    out={}
    for i in range(n):
        row=counts[i]
        if type(row) is not dict or any(not integer(k) or k>=n or not integer(v) or not 1<=v<=MAX_COUNT for k,v in row.items()):
            raise ValueError('invalid edge')
        if sum(row.values())>MAX_COUNT: raise ValueError('row outside numerical envelope')
        out[i]=dict(sorted(row.items()))
    return out

def digest(x):
    return sha256(dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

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

    def local(self, a, b, width):
        key = a, b, width
        cached = self.cache.get(key)
        if cached is not None:
            self.ops["cache_hits"] += 1
            self.cache.move_to_end(key)
            return cached

        first = second = None
        if width == 1:
            candidates = self.pred[b].union(self.prob[a])
            required = len(candidates)+2
            for x in self.low:
                candidates.add(x)
                if len(candidates) == required:
                    break
            self.ops["single_candidates"] += len(candidates)
            left, base = self.prob[a], self.base[a]
            for x in candidates:
                value = (-(left.get(x, base)+self.lp(x, b)), x)
                if first is None or value < first:
                    second, first = first, value
                elif second is None or value < second:
                    second = value
        else:
            if self.middle is None:
                edges = ((-(w+self.base[y]), x, y)
                         for x in self.r for y,w in self.prob[x].items())
                self.middle = tuple(y for _,_,y in nsmallest(2, edges))
                self.ops["middle_edge_visits"] += sum(map(len, self.prob))
            tail = set(self.low[:2]).union(self.middle, self.pred[b])
            for x in self.prob[a]:
                tail.update(self.prob[x])
                self.ops["successor_visits"] += len(self.prob[x])
            self.ops["double_candidates"] += min(2, self.n)*len(tail)
            for y in tail:
                edge = self.lp(y, b)
                for neg, x in self.local(a, y, 1):
                    value = (neg-edge, x, y)
                    if first is None or value < first:
                        second, first = first, value
                    elif second is None or value < second:
                        second = value

        result = (first,) if second is None else (first, second)
        if self.cache_limit:
            self.cache[key] = result
            while len(self.cache) > self.cache_limit:
                self.cache.popitem(last=False)
        return result

    def query(self, contexts, width):
        if type(width) is not int or width not in (1, 2):
            raise ValueError("width")
        if len(contexts) > MAX_CONTEXTS:
            raise ValueError("context limit")
        first = second = near = alternate = None
        for j, (o, a, b, d) in enumerate(contexts):
            if not (integer(o) and integer(a) and integer(b) and integer(d) and d):
                raise ValueError("context")
            a, b = min(a, self.n), min(b, self.n)
            direct, penalty = self.lp(a, b), round(log(d)*SCALE)
            for path in self.local(a, b, width):
                cost = path[0]+direct
                # Remis z wcześniejszym obiektem przegrywa przez j.
                # W obrębie j local() już sortuje po koszcie i ścieżce.
                suffix = (j, *path[1:], o)
                if first is None or cost < first[0]:
                    second, first = first, (cost, *suffix)
                elif second is None or cost < second[0]:
                    second = (cost, *suffix)
                cost += penalty
                if near is None or cost < near[0]:
                    alternate, near = near, (cost, *suffix)
                elif alternate is None or cost < alternate[0]:
                    alternate = (cost, *suffix)
        if first is None:
            return (), ()
        if second is None:
            return (first,), (near,)
        return (first, second), (near, alternate)

@dataclass(frozen=True)
class Binding:
    generation:int
    model_digest:str
    observer:str
    session:str
    training_cutoff:int
    epoch:str
    arithmetic:str=ARITH

@dataclass(frozen=True)
class EdgeContext:
    object_id:int
    left_event:int
    right_event:int
    distance:int
    left_time:int
    right_time:int
    available_at:int

@dataclass(frozen=True)
class Frame:
    binding:Binding
    target_time:int
    decision_time:int
    width:int
    contexts:tuple
    purpose:str='RETROSPECTIVE_RECONSTRUCTION'

@dataclass(frozen=True)
class Outcome:
    status:str
    reason:str
    frame_digest:str|None=None
    ranks:tuple|None=None

class GuardedKernel:
    """Process-local generation/epoch binding; not authentication or durable replay protection."""
    def __init__(self,counts,observer,session,training_cutoff,cache_limit=4096):
        self._lock=RLock();self._generation=0;self._epoch=uuid4().hex;self._cache_limit=cache_limit
        self.replace(counts,observer,session,training_cutoff)
    def replace(self,counts,observer,session,training_cutoff):
        if (type(observer) is not str or not observer.strip() or len(observer)>256 or
            type(session) is not str or not session.strip() or len(session)>256 or not integer(training_cutoff)):
            raise ValueError('invalid provenance envelope')
        c=canonical(counts)
        with self._lock:
            if self._generation and observer==self._binding.observer and session==self._binding.session and training_cutoff<self._binding.training_cutoff:
                raise ValueError('training cutoff rollback')
            m=SparseKernel(c,self._cache_limit)
            b=Binding(self._generation+1,digest({'counts':c,'arithmetic':ARITH}),observer,session,training_cutoff,self._epoch)
            self._candidate=m;self._binding=b;self._generation=b.generation
            return b
    @property
    def binding(self):
        with self._lock:return self._binding
    def query(self,frame):
        with self._lock:
            if type(frame) is not Frame or type(frame.binding) is not Binding or not integer(frame.binding.generation) or not integer(frame.binding.training_cutoff) or frame.binding!=self._binding:
                return Outcome('HOLD','BINDING_MISMATCH')
            if frame.purpose!='RETROSPECTIVE_RECONSTRUCTION':return Outcome('HOLD','PURPOSE_UNSUPPORTED')
            if type(frame.width) is not int or frame.width not in (1,2):return Outcome('HOLD','WIDTH_UNSUPPORTED')
            if not integer(frame.target_time) or not integer(frame.decision_time) or frame.target_time>frame.decision_time or self._binding.training_cutoff>frame.decision_time:
                return Outcome('HOLD','TIME_BOUNDARY')
            if type(frame.contexts) is not tuple or not 1<=len(frame.contexts)<=MAX_CONTEXTS:return Outcome('HOLD','CONTEXT_LIMIT_OR_EMPTY')
            seen=set();rows=[]
            for e in frame.contexts:
                if type(e) is not EdgeContext or not all(integer(v) for v in vars(e).values()):
                    return Outcome('HOLD','MALFORMED_CONTEXT')
                if e.distance==0 or e.object_id in seen:return Outcome('HOLD','INVALID_CONTEXT')
                if not e.left_time<frame.target_time<e.right_time<=e.available_at<=frame.decision_time:return Outcome('HOLD','UNAVAILABLE_EVIDENCE')
                seen.add(e.object_id);rows.append((e.object_id,e.left_event,e.right_event,e.distance))
            receipt=digest({'binding':vars(frame.binding),'target':frame.target_time,'decision':frame.decision_time,'width':frame.width,'purpose':frame.purpose,'contexts':[vars(e) for e in frame.contexts]})
            return Outcome('RANKED_NOT_ATTRIBUTED','CONTRACT_ADMITTED',receipt,self._candidate.query(rows,frame.width))
