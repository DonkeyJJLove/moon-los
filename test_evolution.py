import sqlite3,json,unittest,datetime as dt
from health10 import evolution,record,progress_line

class Evolution(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.executescript('create table config(start,deadline);insert into config values(0,259200);create table cycles(i integer primary key,utc,channels,host,lab,answer);')
    def put(self,t,gap=False,answers=(0,0),ms=7):
        c=[dict(ok=True,gap=False,more=False,count=0) for _ in range(4)]
        c[3]['gap']=gap
        a={m:dict(host=v,ms=ms,lab=1) for m,v in zip(('Bielik','GPT-OSS'),answers)}
        self.db.execute('insert into cycles values((select count(*) from cycles),?,?,?,?,?)',(dt.datetime.fromtimestamp(t,dt.timezone.utc).isoformat(),json.dumps(c),json.dumps(dict(gap=gap)),json.dumps(dict(row=1)),json.dumps(a) if a else None))
    def report(self):return evolution(self.db,600)[0]
    def total(self):return self.report()['windows']['Cała próba']
    def test_gap(self):
        self.put(10,True,(-1,-1));self.put(70)
        x=self.total()
        self.assertEqual((x['full'],x['agree'],x['gap_match'],x['complete_match']),(1,2,1,1))
    def test_missing(self):
        self.put(10,answers=());self.put(70,answers=(False,0))
        x=self.total()
        self.assertEqual((x['full'],x['pair'],x['agree'],x['models']['Bielik']['match']),(2,0,0,0))
    def test_clock(self):
        self.put(300);self.put(301);self.put(580);self.put(579)
        x=self.report()
        self.assertEqual((x['windows']['5 min']['n'],x['lost'],x['expected']),(3,219,10))
        self.assertEqual(x['breaks'],[(3,279),(4,-1)])
    def test_continuous_has_no_percentage_deadline(self):
        self.db.execute('update config set deadline=NULL')
        self.put(10);self.put(70)
        x=self.report()
        self.assertEqual(x['duration_mode'],'continuous')
        self.assertIsNone(x['progress'])
        self.assertEqual(x['expected'],10)
    def test_latency(self):
        for i in range(1,101):self.put(i,ms=i)
        self.assertEqual(self.total()['models']['GPT-OSS']['ms'],[50,95,99])
    def test_empty(self):
        self.assertEqual(self.total()['models']['GPT-OSS']['ms'],[None]*3)
    def test_idempotent(self):
        self.put(30)
        for _ in range(2):record(self.db,'run',self.report())
        self.assertEqual(self.db.execute('select count(*) from evolution').fetchone()[0],1)
    def test_wrong_consensus(self):
        self.put(30,answers=(1,1));x=self.total()
        self.assertEqual((x['agree'],x['complete_match']),(1,0))
    def test_shadow(self):
        from health10 import shadow
        rows=[dict(state='OK',prior=30,count=n,ids={}) for n in [5,0,0,0,5,0,0,0]]
        self.assertEqual(shadow(rows,3),(8,4,6))
        self.assertEqual(shadow(rows,4),(8,1,8))
        rows[-1]['ids']={'42/1':1}
        self.assertEqual(shadow(rows,3),(8,3,7))
    def test_shadow_unknown(self):
        from health10 import shadow
        self.assertEqual(shadow([dict(state='brak',prior=30)],4),(0,0,0))

class More(unittest.TestCase):
    setUp,put,total,report=Evolution.setUp,Evolution.put,Evolution.total,Evolution.report
    def test_invalid_pair(self):
        self.put(5,answers=(False,0))
        self.put(65,answers=(4,None))
        self.assertEqual(self.total()['pair'],0)
        self.assertEqual(self.total()['verified'],0)
    def test_restart(self):
        from health10 import shadow
        seq=[dict(prior=p,state='OK',count=c,ids={}) for p,c in [(0,3),(5,0),(5,0),(5,0)]]
        for k in (3,4):
            self.assertEqual(shadow(seq*2,k),tuple(2*x for x in shadow(seq,k)))

class Segments(unittest.TestCase):
    setUp,put,total,report=Evolution.setUp,Evolution.put,Evolution.total,Evolution.report
    def test_exact_version_identity_and_coverage(self):
        for i in range(5):self.put(60+i*60,gap=i==3,answers=(None,0) if i==0 else (0,0))
        data,_,_=evolution(self.db,600,{2:{'version':10},3:{'version':14}})
        self.assertEqual(sum(r['n'] for r in data['segments']),5)
        self.assertEqual([r['version'] for r in data['segments']],[None,10,14,None,None])
        self.assertEqual(data['windows']['Ostatnie 20 ocen']['n'],5)
        self.assertEqual(data['windows']['Ostatnia pełna godz. UTC']['n'],0)


class ProgressLine(unittest.TestCase):
    def setUp(self):
        self.report=dict(actual=2,expected=10,breaks=[(2,120)],lost=60)
    def test_continuous_does_not_format_none_as_percentage(self):
        line=progress_line(dict(self.report,duration_mode='continuous',progress=None))
        self.assertIn('Czas próby: ciągła, bez terminu końcowego',line)
        self.assertNotIn('%',line)
        self.assertIn('okna 2 / ~10 przy 60 s',line)
        self.assertIn('przerwy 1',line)
        self.assertIn('szacowana strata 60 s',line)
    def test_bounded_trial_keeps_percentage(self):
        line=progress_line(dict(self.report,duration_mode='bounded',progress=42.346))
        self.assertIn('Czas próby 42.35%',line)
    def test_invalid_bounded_percentage_is_explicit(self):
        for value in (None,True,float('nan'),float('inf')):
            with self.subTest(value=value):
                line=progress_line(dict(self.report,duration_mode='bounded',progress=value))
                self.assertIn('brak wiarygodnego postępu',line)
