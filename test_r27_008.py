import itertools
from random import Random
import unittest

from research.r27.kernel_1609 import SparseKernel
from research.r27.factorization_f1 import enumerate_all
from research.r27.local_top2 import LocalTop2
from research.r27.benchmark_k2 import qualify
from research.r27.predictive import ChangeRisk, ReplayRanker
from research.r27.replay_008 import Certificate, adjudicate, chronology
from research.r27.scale_008 import Scores
from research.r27.streaming_top2 import StreamingKernel

EPOCH = ("test", 0)
KEY = ((0, 0, 0, 1),)
COUNTS = {0: {}, 1: {}}


def reference(bits):
    for k in range(min(6, len(bits)), -1, -1):
        outcomes = [bits[i] for i in range(k, len(bits))
                    if bits[i-k:i] == bits[len(bits)-k:]]
        if k == 0 or len(outcomes) >= 4:
            return (sum(outcomes)+.5)/(len(outcomes)+1)


class Predictive(unittest.TestCase):
    def test_prefix_oracle(self):
        rng = Random(2700801)
        for bits in ([0]*70, [0,0,1,1]*35, [rng.randrange(2) for _ in range(310)]):
            model = ChangeRisk()
            for i, y in enumerate(bits):
                self.assertEqual(model.predict(), reference(bits[:i]))
                model.observe(y)

    def test_invalid_labels(self):
        model = ChangeRisk()
        for y in (None, True, 2, 1.0, -1):
            with self.assertRaises(ValueError):
                model.observe(y)
        self.assertEqual(model.predict(), 0.5)

    def test_false_negative_does_not_authorize_reuse(self):
        series = ReplayRanker(COUNTS, 1)
        for i in range(49):
            value = series.query(EPOCH, i, KEY)
        p = series.predict(EPOCH, 49)
        self.assertLess(p, .5)
        old = series.reused
        self.assertGreater(old, 0)
        changed = ((1, 0, 0, 1),)
        actual = series.query(EPOCH, 49, changed)
        self.assertNotEqual(actual, value)
        self.assertEqual(actual, enumerate_all(COUNTS, changed, 1))
        self.assertEqual(series.reused, old)

    def test_session_generation_and_discontinuity(self):
        for epoch in (("other", 0), ("test", 1), ("test", False)):
            s = ReplayRanker(COUNTS, 2)
            s.query(EPOCH, 0, KEY)
            with self.assertRaises(ValueError):
                s.query(epoch, 1, KEY)
            self.assertIsNone(s.predict(EPOCH, 1))
        for mode in ("full", "last", "M1"):
            s = ReplayRanker(COUNTS, 1, mode)
            s.query(EPOCH, 0, KEY)
            self.assertIsNone(s.predict(EPOCH, 4))
            s.query(EPOCH, 4, KEY)
            s.query(EPOCH, 4, KEY)
            self.assertEqual(s.reused, 0)

    def test_empty_gap_and_malformed(self):
        s = ReplayRanker(COUNTS, 1)
        for bad in (None, (KEY[0], KEY[0]), ((True,0,0,1),), ((1,0,0,0),), []):
            self.assertEqual(s.query(EPOCH, 0, ()), ((), ()))
            with self.assertRaises(ValueError):
                s.query(EPOCH, 1, bad)
            self.assertIsNone(s.predict(EPOCH, 1))

    def test_exact_key_all_fields(self):
        for row in ((2,0,0,1), (0,1,0,1), (0,0,1,1), (0,0,0,2)):
            s = ReplayRanker(COUNTS, 1, "last")
            s.query(EPOCH, 0, KEY)
            s.query(EPOCH, 1, (row,))
            self.assertEqual(s.reused, 0)

    def test_no_future_information(self):
        def forecasts(future):
            s = ReplayRanker(COUNTS, 2)
            trace = []
            for i, q in enumerate([KEY, (), KEY]*12+[future]):
                trace.append(s.predict(EPOCH, i))
                s.query(EPOCH, i, q)
            return trace
        self.assertEqual(forecasts(KEY), forecasts(()))

    def test_denominators(self):
        s = Scores()
        self.assertIsNone(s.report()["coverage"])
        s.add((.5, 0, .5, .5), 1, 0)
        self.assertIsNone(s.report()["fpr"])
        self.assertEqual(s.report()["tp"], 1)
        s.add((.1, 1, .5, .5), 1, 1)
        s.add((.7, 0, .5, .5), 0, 2)
        self.assertEqual(s.report()["ber"], .75)

    def test_revocation_after_common_error(self):
        gate = Certificate(dict(agree_ok=3, agree_wrong=0))
        pair = (((0, 0, 1, 2, 7),),)*2
        wrong = adjudicate(pair, [[1,7],[2,8]])
        self.assertEqual(wrong["type_only"], 1)
        self.assertEqual(gate.consume(wrong)["revoked"], 1)
        self.assertEqual(gate.consume(adjudicate(pair, [[1,7],[2,7]]))["hold"], 1)
        self.assertFalse(Certificate(dict(agree_ok=3, agree_wrong=1)).valid)

    def test_chronology(self):
        def stamp(t):
            return "2026-12-19T22:"+t+"+00:00"
        f = dict(cycle=[1,stamp("00:00")], forecast_utc=stamp("00:10"),
                 windows=[dict(seconds=60, next_empty=True)])
        row = [2,stamp("01:10"),True,True,False]
        c = dict(early=[row], utc=stamp("02:00"))
        self.assertTrue(chronology(f,c)["match"])
        for rows in ([], [row,row], [[2,stamp("00:10"),True,True,False]],
                     [[2,stamp("01:11"),True,True,False]], [[2,row[1],False,True,False]]):
            with self.assertRaises(ValueError):
                chronology(f, dict(c, early=rows))

    def test_streaming_ties_penalty_and_order(self):
        for counts in ({0:{}}, COUNTS, {0:{1:5},1:{0:7}}):
            for width in (1,2):
                k = StreamingKernel(counts, 1)
                for q in itertools.permutations([(5,0,0,2),(4,1,0,1),(3,0,1,1)]):
                    self.assertEqual(k.query(q,width), enumerate_all(counts,q,width))
                self.assertEqual(k.query([],width), ((),()))
                self.assertEqual(k.query(KEY,width), enumerate_all(counts,KEY,width))
                unknown = [(5,19,23,2)]*64
                self.assertEqual(k.query(unknown,width), SparseKernel(counts).query(unknown,width))

    def test_streaming_contract(self):
        for cls in (SparseKernel, StreamingKernel, LocalTop2):
            for q,w in ((KEY,True), (KEY,3), (KEY*65,1), (((0,0,0,0),),2),
                        (((0,True,0,1),),1), (((0,-1,0,1),),1)):
                with self.assertRaises(ValueError):
                    cls(COUNTS).query(q,w)

    def test_exact_local_cache_and_operations(self):
        for limit in (0, 1, 2, 8, 4096):
            for counts in ({0:{}}, COUNTS, {0:{1:1,2:1},1:{1:1},2:{0:7}}):
                ref, new = SparseKernel(counts, limit), LocalTop2(counts, limit)
                for w, a, b in itertools.product((1,2), range(5), range(5)):
                    q = [(0,a,b,1), (1,b,a,2), (2,a,b,3)]
                    self.assertEqual(new.query(q,w), ref.query(q,w))
                    self.assertEqual(new.ops, ref.ops)
                    self.assertEqual(list(new.cache.items()), list(ref.cache.items()))
                    self.assertEqual(new.query(q,w), ref.query(q,w))

    def test_k2_threshold(self):
        sample = dict(n=8000, mismatches=0, paired_savings=[.1,.1],
                      measurements={"LocalTop2":{"runs":[[100,100,5000000]]*10}})
        self.assertTrue(qualify(sample,8000))
        self.assertFalse(qualify(sample,20000))
        self.assertFalse(qualify(dict(sample,mismatches=1),8000))
        self.assertFalse(qualify(dict(sample,paired_savings=[.20,.0999]),8000))
        sample["measurements"]["LocalTop2"]["runs"][5] = [100,100,5000001]
        self.assertFalse(qualify(sample,8000))
