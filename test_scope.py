from test_guard import unittest,patch,m,gate,sqlite3,snapshot
import scope3 as s
class Policy(unittest.TestCase):
 def setUp(self):
    self.db=sqlite3.connect(':memory:');m.init(self.db);gate.prepare(self.db)
 def tearDown(self):self.db.close()
 def test_all(self):
    ans={a:dict(model=v) for a,v in s.MODELS.items()}
    for mask in range(32):
     for j,name in enumerate(s.MODELS):
      for k,kind in enumerate(('review','summary')):
       for gap in (False,True):
        self.assertEqual(not s.restrict(mask,name,kind,gap,ans),bool(mask&(1<<(j*2+k))) and (not gap or (not k and bool(mask&16))))
    self.assertTrue(s.restrict(31,'Unknown','review',False,ans))
    self.assertTrue(s.restrict(31,'Bielik','review',False,{}))
 def test_policy(self):
    with patch.object(s.os,'getlogin',return_value='operator'):
     s.deploy(self.db,1,0)
     for rev,mask in [(1,31),(2,36),(2,True)]:
        with self.assertRaises(ValueError):s.deploy(self.db,rev,mask)
     s.deploy(self.db,2,0,True)
     self.assertEqual(s.active(self.db),(3,31))
 def test_replay(self):
    with patch.object(m,'collect',return_value=snapshot()),patch.object(m,'classify',side_effect=lambda p,d:dict(model=list(s.MODELS.values())[int(p==8772)],ms=10,host=0,lab=0)):
        m.cycle(self.db)
    self.assertEqual(s.preview(self.db,31),{'ALLOW':1})
    self.assertEqual(s.preview(self.db,0),{'HOLD':1})
    self.assertEqual(s.view(self.db)['series'][0][2:6],[0,4,2,10])
    self.assertEqual(self.db.execute('select count(*) from notes').fetchone()[0],0)
