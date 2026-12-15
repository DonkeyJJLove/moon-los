import monitor3 as m
import unittest
from itertools import product
class Rows(unittest.TestCase):
    def test_priority(self):
        for a,b,c,gap in product((0,1,7), (0,1,14), (0,2,20), (True,False)):
            x=dict(defender_1116=a,critical=b,errors=c,gap=gap)
            packet,labels=m.model_rows([[3,0,a],[2,0,b],[1,0,c],[4,1,None if gap else 1]])
            n=next((i for i,l,r in packet if l!=r),0)
            self.assertEqual(m.decode(m.encode(dict(row=n)),labels),(n,m.priority(x)))
    def test_invalid(self):
        for v in ['{"row":-1}', '{"row":0,"row":2}', '{"row":true}','{"row":5}','{"row":4,"command":"bad"}','{"row":1.0}']:
            with self.assertRaises(ValueError):m.decode(v,[0,3,2,1,-1])
    def test_lab(self):
        for i in range(6):
            rows,expected,_=m.fixture(i)
            packet,labels=m.model_rows(rows)
            self.assertEqual(labels[next((i for i,l,r in packet if l!=r),0)],expected)
if __name__=='__main__':unittest.main()
