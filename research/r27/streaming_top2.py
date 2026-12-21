"""K1. Dokładna agregacja TOP-2 na migawce SparseKernel, wyłącznie badawczo."""
from math import log
from reconstruction27 import MAX_CONTEXTS, SCALE, integer
from research.r27.kernel_1609 import SparseKernel


class StreamingKernel(SparseKernel):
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
