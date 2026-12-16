import unittest
from layer_evidence import assess, evaluate_layers, link


class Layers(unittest.TestCase):
    def test_L01_energy(self):
        r=assess('L1',dict(watts=[5,5,11],seconds=10,errors=[7,2],calibrated=False),[4,6])
        self.assertEqual((r['joules'],r['outside'],r['errors'],r['support']),(210,[3],None,1))
    def test_L02_transfer(self):
        d=dict(before=['P1','V10'],after=['P2','V20'])
        self.assertEqual([assess('L2',d,p)['allowed'] for p in (False,True,None)],[False,True,None])
        self.assertTrue(assess('L2',d,True)['changed'])
    def test_L03_route(self):
        d=dict(before=['A','B'],after=['A','B'],routes=['R1','R2'])
        self.assertFalse(assess('L3',d,None)['changed'])
        self.assertTrue(assess('L3',d,None)['route_changed'])
    def test_L04_flow(self):
        for t,expected in (([0,10,20,30,40,50],10),([0,1,2,48,49,50],46),([],None)):
            self.assertEqual(assess('L4',dict(starts=t),20)['longest'],expected)
    def test_L05_auth(self):
        for latest,expected in (([],False),([[2500,True,1]],True)):
            self.assertEqual(assess('L5',dict(times=[1000,3000],generation=1),[[0,True,1],[2000,False,1]]+latest)['allowed'],[True,expected])
    def test_L06_value(self):
        a,b=dict(q=None,n=1),dict(n=1,q=None)
        self.assertEqual(assess('L6',[a,b,dict(n=1,q=0)],None)['changed_at'],[2])
        self.assertIsNone(assess('L6',[a,None,b],None)['changed_at'])
    def test_L07_effect(self):
        for values,total in (([60,60],120),([60],60),([],None)):
            self.assertEqual(assess('L7',dict(receipts=values),100)['total'],total)
    def test_L08_link(self):
        a=dict(run='R',space='S',observed_from=0,observed_until=10,precision_ms=1,clock_error_ms=0,independent_origin='A')
        self.assertFalse(link(a,a)['confirmed'])
        b=dict(a,operation='O')
        self.assertEqual(link(b,b),dict(confirmed=True,precedes=False,support=1))
        self.assertFalse(link(b,dict(b,run='other'))['confirmed'])
        self.assertEqual(len(evaluate_layers(dict(run='R',space='S'),[],{})),7)
