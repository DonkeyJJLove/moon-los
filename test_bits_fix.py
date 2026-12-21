import unittest
from hypotheses_v2 import connections
def row(i,event,field,value):
 return dict(log='Microsoft-Windows-Bits-Client/Operational',provider='Microsoft-Windows-Bits-Client',record=i,utc=f'2026-12-21T09:00:{i:02}Z',id=event,data={field:value})
class Bits(unittest.TestCase):
 def test_two(self):
    self.assertEqual(connections(dict(enumerate([row(1,3,'jobId','a'),row(2,59,'transferId','b'),row(3,60,'transferId','b'),row(4,4,'jobId','a')]))),[(2,3),(1,4)])
 def test_mismatch(self):
    self.assertEqual(connections(dict(enumerate([row(1,59,'transferId','a'),row(2,60,'transferId','b')]))),[])
 def test_cross_type(self):
    self.assertEqual(connections(dict(enumerate([row(1,3,'jobId','a'),row(2,60,'transferId','a')]))),[])
 def test_reverse(self):
    self.assertEqual(connections(dict(enumerate([row(1,60,'transferId','a'),row(2,59,'transferId','a')]))),[])
