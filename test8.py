import sqlite3,sys,json,unittest,tempfile
from pathlib import Path
import health10 as h
class Test(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.dir=self.root/'runs';self.run='20000101T000000000000Z';self.path=self.dir/self.run;self.path.mkdir(parents=True)
    (self.dir/'last.txt').write_text(self.run)
    self.db=sqlite3.connect(self.path/'data.sqlite')
    self.db.executescript('create table cycles(i,utc,channels,answer,host);create table actions(i,decision,proposed);create table notes(i,kind);create table bindings(i,rev);')
 def tearDown(self):self.db.close();self.tmp.cleanup()
 def put(self,i,gap=False):
    a={'Bielik':{'host':0,'ms':12},'GPT-OSS':{'host':0,'ms':42}}
    c=[{'ok':True,'count':0} for _ in range(4)]
    if gap:c[-1]['ok']=False;a['Bielik']={'host_error':'ValueError'}
    self.db.execute('insert into cycles values(?,?,?,?,?)',(i,'2026-12-15T10:%02d:00+00:00'%i,json.dumps(c),json.dumps(a),'{}'));self.db.commit()
 def test_idempotence(self):
    self.put(0);first=h.run(self.root);self.assertEqual(first['events'],h.run(self.root)['events']);self.assertEqual(len(first['events']),4)
 def test_gap(self):
    self.put(0,True);self.put(5);r=h.run(self.root);self.assertIn('1 / 2',r['summary'][3]);self.assertEqual(r['summary'][4][2],'1 / 2');self.assertIn('— 1.',r['notes'][0])
 def test_streak(self):
    self.put(0);self.put(1,True);self.put(2,True)
    self.assertIn('kolejne niepełne odczyty: 2',h.run(self.root)['notes'][0])
    self.assertIn('okno 1',h.run(self.root)['notes'][0])
 def test_past(self):
    self.put(0,True)
    for i in range(1,21):self.put(i)
    r=h.run(self.root);self.assertEqual(r['summary'][4][2:4],['20 / 20','20 / 21'])
 def test_bad_note(self):
    self.put(0);self.db.execute("insert into actions values(0,'HOLD','review')");self.db.execute("insert into notes values(0,'review')");self.db.commit()
    self.assertTrue(any(x[2:4]==('Rejestr','BŁĄD') for x in h.run(self.root)['events']))
 def test_missing(self):
    (self.dir/'last.txt').write_text('..')
    with self.assertRaises(ValueError):h.run(self.root)
 def test_noise(self):
    f=self.root/'model-local';f.mkdir();(f/'feeds-20261215.jsonl').write_text('bad\n'+json.dumps(dict(name='A',prior=0,pace=5,utc='2026-12-15T10:00:00Z')))
    data,n=h.feeds(f);self.assertEqual((data[0][2],n),(0,1))
if __name__=='__main__':unittest.main()
