import importlib.util
import random
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
S=importlib.util.spec_from_file_location("p21",HERE/"R27.003-P21-runner.py")
P=importlib.util.module_from_spec(S);S.loader.exec_module(P)

class P21RunnerTests(unittest.TestCase):
    def test_new_fixture_balance_and_kernel(self):
        fs=P.validate()
        self.assertEqual(len(fs),50)
        self.assertEqual(sum(P.P.oracle(f)==P.HOLD for _,f in fs),25)

    def test_tokenization_is_unique_per_model_fixture_group(self):
        fs=P.fixtures()
        cases=P.tokenization_cases(fs)
        keys=[(m,k,g) for m,k,_,g in cases]
        self.assertEqual(len(cases),200)
        self.assertEqual(len(set(keys)),200)

    def test_randomized_blocks_cover_same_cells(self):
        fs=P.fixtures()
        cells=[(m,k,g,t) for k,_ in fs for g in P.GROUPS for t in (False,True) for m in P.L.PORTS]
        self.assertEqual(len(cells),400)
        a=cells.copy();random.Random(2700381).shuffle(a)
        b=cells.copy();random.Random(2700382).shuffle(b)
        self.assertEqual(set(a),set(b))
        self.assertNotEqual(a,b)

if __name__=="__main__":
    unittest.main()
