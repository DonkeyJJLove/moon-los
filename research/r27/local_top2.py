"""K2. Strumieniowe minima lokalne z zachowaniem leksykograficznych remisów."""
from heapq import nsmallest
from research.r27.streaming_top2 import StreamingKernel


class LocalTop2(StreamingKernel):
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
