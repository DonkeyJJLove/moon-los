import unittest,tempfile,pathlib,sqlite3
from contextlib import closing
from dataclasses import replace
from causal22_marker import MarkerSession
from causal22_recovery import recover
class RecoveryTests(unittest.TestCase):
 def test_controls(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'effect';p.write_bytes(b'hello')
   db=pathlib.Path(d)/'journal.db';s=MarkerSession('g');a=s.observe(p);b=s.observe(p)
   with closing(sqlite3.connect(db)) as c:
    c.execute('create table receipts(generation,object_id,digest,clock_domain,sequence,tick)')
    c.execute('insert into receipts values(?,?,?,?,?,?)',tuple(vars(a).values()));c.commit()
   original=db.read_bytes()
   self.assertEqual(recover(db,'g',b,verified=True),'RECOVERED')
   self.assertEqual(db.read_bytes(),original)
   self.assertEqual(recover(db,'g',b),'HOLD')
   self.assertEqual(recover(db,'old',b,verified=True),'HOLD')
   self.assertEqual(recover(db,'g',replace(b,digest='b'*64),verified=True),'HOLD')
   self.assertEqual(recover(db,'g',replace(b,clock_domain='other'),verified=True),'HOLD')
   self.assertEqual(recover(db,'g',replace(b,sequence=1),verified=True),'HOLD')
   with closing(sqlite3.connect(db)) as c:
    c.execute('insert into receipts select * from receipts');c.commit()
   self.assertEqual(recover(db,'g',b,verified=True),'HOLD')
   with closing(sqlite3.connect(db)) as c:c.execute('delete from receipts');c.commit()
   self.assertEqual(recover(db,'g',b,verified=True),'HOLD')
   self.assertEqual(recover(pathlib.Path(d)/'missing','g',b,verified=True),'HOLD')
