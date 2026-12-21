"""R27.008-M1. Warstwa laboratoryjna nad SparseKernel na zweryfikowanych danych.

Jeden strumień na instancję. Bez uprawnień, atrybucji ani pomijania odczytów.
Na granicy z systemem nadal obowiązuje GuardedKernel.
"""
from reconstruction27 import integer, MAX_CONTEXTS
from research.r27.kernel_1609 import SparseKernel


class ChangeRisk:
    """Drzewo binarnych sufiksów. Korzeń ma indeks 1. Każdy krok ma koszt O(7)."""

    def __init__(self):
        self.ones = [0] * 128
        self.count = [0] * 128
        self.bits = 0

    def _p(self, i):
        return (self.ones[i] + 0.5) / (self.count[i] + 1)

    def predict(self):
        for size in (64, 32, 16, 8, 4, 2):
            i = size | (self.bits & (size - 1))
            if self.count[i] >= 4:
                return self._p(i)
        return self._p(1)

    def controls(self):
        return self.bits & 1, self._p(1), self._p(2 | (self.bits & 1))

    def observe(self, y):
        if type(y) is not int or y not in (0, 1):
            raise ValueError("binary label")
        limit = 1 << min(self.count[1], 6)
        for size in (1, 2, 4, 8, 16, 32, 64):
            if size > limit:
                break
            i = size | (self.bits & (size - 1))
            self.count[i] += 1
            self.ones[i] += y
        self.bits = ((self.bits << 1) | y) & 63


class ReplayRanker:
    """Każda instancja wiąże jedną niezmienną migawkę i szerokość.

    Pusty poprawny kontekst ma dwa puste rankingi. Brak wejścia przerywa serię.
    predict() nie zależy od przyszłego klucza. Dopiero query() sprawdza dowód.
    """

    def __init__(self, counts, width, mode="M1"):
        if type(width) is not int or width not in (1, 2) or mode not in ("full", "last", "M1"):
            raise ValueError("contract")
        self._width = width
        self._kernel = SparseKernel(counts)
        self._mode = mode
        self._bound = None
        self.reused = 0
        self.reset()

    def reset(self):
        self._key = self._result = self._epoch = self._next = None
        self._risk = ChangeRisk() if self._mode == "M1" else None

    def predict(self, epoch, step):
        if not (type(epoch) is tuple and len(epoch) == 2 and type(epoch[0]) is str
                and epoch[0].strip() and integer(epoch[1]) and integer(step)):
            self.reset()
            raise ValueError("provenance")
        if self._bound is not None and epoch != self._bound:
            self.reset()
            raise ValueError("new snapshot required")
        if self._epoch != epoch or self._next != step or self._risk is None:
            return None
        return self._risk.predict()

    def query(self, epoch, step, key):
        p = self.predict(epoch, step)
        if self._epoch != epoch or self._next != step:
            self.reset()
        if (type(key) is not tuple or len(key) > MAX_CONTEXTS
                or any(type(row) is not tuple or len(row) != 4
                       or not all(map(integer, row)) or not row[3] for row in key)
                or len({r[0] for r in key}) != len(key)):
            self.reset()
            raise ValueError("incomplete or invalid key")
        reuse = self._mode == "last" or (p is not None and p < 0.5)
        if reuse and key == self._key:
            value = self._result
            self.reused += 1
        else:
            value = self._kernel.query(key, self._width)
        if self._risk is not None and self._result is not None:
            self._risk.observe(int(value != self._result))
        self._key, self._result = key, value
        self._bound = self._epoch = epoch
        self._next = step + 1
        return value
