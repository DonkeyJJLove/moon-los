import unittest,tempfile,pathlib,sqlite3
from contextlib import closing
from dataclasses import replace
from causal22_marker import MarkerSession
from causal22_twopass import Case,observe
class IntegratedTests(unittest.TestCase):
 def test_real_recovery_and_conflicts(self):
  with tempfile.TemporaryDirectory() as d:
   root=pathlib.Path(d); p=root/'effect';p.write_bytes(b'R22')
   s=MarkerSession('g');a=s.observe(p);b=s.observe(p)
   db=root/'journal.db'
   with closing(sqlite3.connect(db)) as c:
    c.execute('create table receipts(generation,object_id,digest,clock_domain,sequence,tick)')
    c.execute('insert into receipts values(?,?,?,?,?,?)',tuple(vars(a).values()));c.commit()
   cases=[Case('direct','g',b,a,verified=True),Case('recover','g',b,journal=str(db),verified=True),Case('conflict','g',b,replace(a,digest='b'*64),str(db),True),Case('replay','old',b,journal=str(db),verified=True),Case('missing','g',b,journal=str(root/'missing'),verified=True),Case('untrusted','g',b,journal=str(db))]
   self.assertEqual(observe(cases,1000000000),dict(direct='BOUND',recover='RECOVERED',conflict='HOLD',replay='HOLD',missing='HOLD',untrusted='HOLD'))
   p.rename(root/'old');p.write_bytes(b'R22')
   self.assertEqual(observe([Case('swap','g',s.observe(p),journal=str(db),verified=True)],1000000000),{'swap':'HOLD'})
   with closing(sqlite3.connect(db)) as c:c.execute('insert into receipts select * from receipts');c.commit()
   self.assertEqual(observe([cases[1]],1000000000),{'recover':'HOLD'})
 def test_invalid_batches(self):
  for cases,budget in [(None,1),([],True),([],-1),([None],1),([Case('', 'g',None)],1),([Case(str(i),'g',None) for i in range(4097)],1)]:
   with self.subTest(budget=budget):
    with self.assertRaises(ValueError):observe(cases,budget)
 def test_malformed_current(self):
  self.assertEqual(observe([Case('x','g',None,journal='missing',verified=True)],1000000000),{'x':'HOLD'})
