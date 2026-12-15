import unittest
class AlertTests(unittest.TestCase):
    def test_triage(self):
        import sqlite3,sys,json
        import monitor3,gate3,alarm12
        db=sqlite3.connect(':memory:');monitor3.init(db);gate3.prepare(db)
        def put(i,count=0,ok=True,extra=None):
         c=[dict(ok=True,count=0,groups={},gap=False,more=False) for x in range(4)]
         c[3].update(count=count,ok=ok,groups={'5379/0':count} if count else {})
         if extra:c[2]['groups']=extra
         db.execute("insert into cycles values(?,?,?,?,?,?)",(i,f'2026-12-15T09:{i:02}:00+00:00',json.dumps(c),'{}','{}','{}'))
        def get():return [r['key'] for r in alarm12.alerts(db,120)['items']]
        for i in range(5):put(i)
        assert not get()
        put(5,1339);assert get()==['burst3']
        put(6,0,False);assert get()==['burst3','gap']
        put(7,1500);assert get()==['burst3','gap']
        put(8,extra={'1116/3':1});assert get()[0]=='def'
        db.execute("insert into actions values(8,'x','HOLD','','Bielik','review','GPT-OSS')")
        db.execute("insert into bindings values(8,1)");db.execute("insert into notes values(8,'review','x')")
        assert 'ledger' in get()
        for i in range(9,30):put(i)
        def change(i,fields):
         c=json.loads(db.execute('select channels from cycles where i=?',(i,)).fetchone()[0])
         for j,v in fields.items():c[j].update(v)
         db.execute('update cycles set channels=? where i=?',(json.dumps(c),i))
        change(29,{0:{'protection':{'Realtime':True}}})
        def recent():return [a['key'] for a in alarm12.alerts(db,120)['items'] if a['number']==31]
        put(30)
        assert recent()==[]
        change(30,{0:{'groups':{'7011/4':1},'count':1}})
        assert recent()==[]
        change(30,{1:{'groups':{'7012/4':1},'count':1}})
        assert recent()==['novel']
        change(30,{0:{'protection':{'Realtime':False}}})
        assert set(recent())=={'change','novel'}
        change(30,{3:{'ok':False,'gap':True}})
        assert set(recent())=={'change','gap'}
        db.execute("update cycles set utc='2026-12-15T10:00:00+00:00' where i=30")
        assert recent()==['gap']
        db.close()
    def test_denial_vs_empty(self):
        import alarm12 as a
        c=[dict(ok=True,groups={},gap=False,more=False,count=0) for _ in range(4)]
        c[3].update(ok=False,gap=True,category='denied',root='UnauthorizedAccessException')
        text=a.facts(c,{},None,None,None,None,None)
        self.assertIn('odmowa dostępu   •   —',text)
        self.assertIn('System   •   pełny   •   0',text)
        self.assertIn('UnauthorizedAccessException',text)
    def test_recovery(self):
        import alarm12 as a,json
        r=json.dumps([dict(ok=True,groups={},gap=False,more=False,count=8)]*4)
        after=a.followup([(k,None,r) for k in range(174,180)],[3])
        self.assertIn('Okno 175   •   Security 8',after)
        self.assertNotIn('Okno 178',after)
        self.assertNotIn('Defender',after)

class RecoveryTests(unittest.TestCase):
    def series(self,pattern,offsets=None,other=''):
        import alarm12,datetime
        samples=[]
        for i,k in enumerate(pattern):
            f=[dict(ok=True,gap=False,more=False,count=0) for _ in range(4)]
            for j,state in [(3,k),(0,other[i] if other else '.')]:
                if state=='x':f[j]['ok']=False
                if state=='m':f[j]['more']=True
                if state=='g':f[j]['gap']=True
            samples.append((i+1,datetime.datetime(2020,1,1)+datetime.timedelta(seconds=offsets[i] if offsets else 60*i),f))
        return alarm12.recovery(samples)
    def test_empty_valid(self):
        self.assertEqual(self.series('xx...')[1,3],[1,2,5,3])
    def test_backlog(self):
        self.assertEqual(self.series('x..m..')[1,3],[1,1,None,2])
    def test_independent(self):
        d=self.series('x...g.',other='xx..x.')
        self.assertEqual(d[1,3][2],4)
        self.assertIsNone(d[1,0][2])
        self.assertEqual(d[5,3],[5,5,None,1])
    def test_time_gap(self):
        for times in [[0,60,151,211],[0,60,60,120],[0,60,31,91]]:
            self.assertEqual(self.series('x...',times)[1,3][3],2)
    def test_series_break(self):
        self.assertEqual(self.series('xx',[0,200])[1,3][:2],[1,1])
    def test_two_then_pause(self):
        self.assertEqual(self.series('x.....',[0,60,120,240,300,360])[1,3][2],6)

class Relations(unittest.TestCase):
    def test_reference(self):
        from alarm12 import evidence_ids
        for bad in ([],['fake'],['w1','fake'],'w1'):
            self.assertFalse(evidence_ids(bad,{'w1'}))
        self.assertTrue(evidence_ids(['w1'],{'w1'}))

class HunterReplay(unittest.TestCase):
    def setUp(self):
        import monitor3,gate3,sqlite3
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        monitor3.init(self.db);gate3.prepare(self.db)
    def add(self,i,counts,missing=None,new=False):
        import json
        cc=[dict(ok=j!=missing,count=v,groups={str(j+10*new)+'/4':v} if v else {},gap=j==missing,more=False) for j,v in enumerate(counts)]
        self.db.execute('insert into cycles values(?,?,?,?,?,?)',(i,'2026-01-01T10:%02d:00+00:00'%i,json.dumps(cc),'{}','{"correct":true}','{}'))
    def view(self):
        import alarm12
        return alarm12.alerts(self.db,60)
    def test_equal_totals(self):
        for i in range(20):self.add(i,[2,0,0,0] if i%2 else [0,2,0,0])
        self.assertFalse(self.view()['extra'])
        self.add(20,[1,1,0,0])
        z=self.view()
        self.assertEqual(z['extra'][0]['sources'],[0,1])
        self.assertEqual(z['points'][-1]['before'],[10,10,0,0])
        self.assertEqual(z,self.view())
    def test_shared_case(self):
        for i in range(20):self.add(i,[2,0,0,0] if i%2 else [0,2,0,0])
        self.add(20,[1,1,0,0],new=True)
        z=self.view()
        self.assertEqual((len(z['items']),len(z['extra']),z['totals']['relations']),(1,0,1))
        self.assertIn('razem',z['items'][0]['details'])
    def test_gap_independent(self):
        for i in range(6):self.add(i,[1,0,0,0])
        self.add(6,[120,0,0,0],3)
        z=self.view()
        self.assertEqual({x['key'] for x in z['items']},{'burst0','gap'})
        self.assertEqual(z['points'][-1]['counts'],[120,0,0,None])
    def test_empty(self):
        self.assertEqual(self.view()['points'],[])
    def test_high_backlog(self):
        import json
        for i in range(6):self.add(i,[0,0,0,0])
        self.add(6,[0,0,0,700])
        c=json.loads(self.db.execute('select channels from cycles where i=6').fetchone()[0])
        c[3]['more']=True
        self.db.execute('update cycles set channels=? where i=6',(json.dumps(c),))
        z=self.view()
        self.assertEqual([x['key'] for x in z['items']],['gap'])
        self.assertEqual(z['points'][-1]['backlog'],[3])
    def test_r1_independent_channel_gap(self):
        for i in range(20):self.add(i,[2,0,0,0] if i%2 else [0,2,0,0])
        self.add(20,[2,0,0,0])
        self.add(21,[1,1,0,0])
        def result():
            z=self.view()
            return [(s['number'],s['sources']) for s in z['extra']]
        expected=result()
        self.assertIn((22,[0,1]),expected)
        import json
        for missing in (3,1):
            c=json.loads(self.db.execute('select channels from cycles where i=20').fetchone()[0])
            c[3].update(ok=True,gap=False)
            c[missing].update(ok=False,gap=True)
            self.db.execute('update cycles set channels=? where i=20',(json.dumps(c),))
            self.assertEqual(result(),expected if missing==3 else [])
    def test_pair_current_unknown_and_time_break(self):
        for i in range(20):self.add(i,[2,0,0,0] if i%2 else [0,2,0,0])
        self.add(20,[1,1,0,0],3)
        z=self.view()
        self.assertEqual(z['extra'][0]['sources'],[0,1])
        self.assertEqual(z['extra'][0]['relations'][0]['windows'],list(range(1,21)))
        self.add(21,[1,1,0,0],3)
        self.assertEqual(self.view()['extra'][-1]['relations'][0]['windows'],list(range(1,21)))
        self.db.execute("update cycles set utc='2026-01-01T10:25:00+00:00' where i=21")
        self.assertEqual(len(self.view()['extra']),1)
    def test_episode_preserves_raw_windows(self):
        for i in range(7):self.add(i,[0,0,0,0],3 if i in (0,1,3,4,5) else None)
        z=self.view()
        self.assertEqual([g['windows'] for g in z['episodes']],[[1,2],[4,5,6]])
        self.assertEqual(len(z['items']),5)
    def test_observer_exact_and_conflict(self):
        import pathlib,tempfile,sqlite3,alarm12
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);(root/'diagnostics').mkdir()
            db=sqlite3.connect(root/'diagnostics'/'health.sqlite')
            db.execute('create table evolution(run,window_id,version)')
            db.executemany('insert into evolution values(?,?,?)',[('a',1,10),('a',3,10),('a',4,14),('a',4,10),('b',2,14)])
            db.commit();db.close()
            v=alarm12.observer_versions(root,'a')
            self.assertEqual(v[1]['version'],10)
            self.assertNotIn(2,v)
            self.assertIsNone(v[4]['version'])
    def test_retained_reference_across_range(self):
        for i in range(20):self.add(i,[2,0,0,0] if i%2 else [0,2,0,0])
        for i in range(20,59):self.add(i,[1,1,0,0],3)
        import alarm12
        full=alarm12.alerts(self.db,60)
        short=alarm12.alerts(self.db,15)
        # Exact same retained evidence at the same final point despite shorter view.
        self.assertEqual(full['points'][-1]['pairs'],short['points'][-1]['pairs'])
        self.assertEqual(short['points'][-1]['pairs'][0]['windows'],list(range(1,21)))
    def test_both_model_hypotheses_invalid(self):
        import alarm12
        c=[dict(ok=True,gap=False,more=False,count=0) for _ in range(4)]
        c[3]['gap']=True
        p=alarm12.hypothesis_packet('run-a',1,[],{1:c},'R1-15')
        self.assertIsNone(p['evidence'][-1]['count'])
        base=dict(packet_id=p['packet_id'],model_id='Bielik',change='zmiana',alternative='plan',falsifier='brak',check='porównaj',unknown='przyczyna')
        a=dict(base,evidence_ids=['w1:fake']);b=dict(a)
        self.assertFalse(alarm12.validate_hypothesis(a,p,'Bielik'))
        self.assertFalse(alarm12.validate_hypothesis(b,p,'GPT-OSS'))
        self.assertTrue(alarm12.validate_hypothesis(dict(base,evidence_ids=[p['evidence'][0]['evidence_id']]),p,'Bielik'))

    def test_hypothesis_cross_run_revision_and_integrity(self):
        import alarm12,copy
        c=[dict(ok=True,gap=False,more=False,count=0) for _ in range(4)]
        p=alarm12.hypothesis_packet('run-a',1,[],{1:c},'R1-15')
        q=alarm12.hypothesis_packet('run-b',1,[],{1:c},'R1-15')
        r=alarm12.hypothesis_packet('run-a',1,[],{1:c},'R1-15-revised')
        reply=dict(packet_id=p['packet_id'],model_id='Bielik',evidence_ids=[p['evidence'][0]['evidence_id']],
                   change='zmiana',alternative='plan',falsifier='brak',check='porownaj',unknown='przyczyna')
        self.assertTrue(alarm12.validate_hypothesis(reply,p,'Bielik'))
        self.assertFalse(alarm12.validate_hypothesis(reply,p,'GPT-OSS'))
        self.assertFalse(alarm12.validate_hypothesis(reply,q,'Bielik'))
        self.assertFalse(alarm12.validate_hypothesis(reply,r,'Bielik'))
        tampered=copy.deepcopy(p);tampered['evidence'][0]['count']=12
        self.assertFalse(alarm12.validate_hypothesis(reply,tampered,'Bielik'))
        duplicate=dict(reply,evidence_ids=reply['evidence_ids']*2)
        self.assertFalse(alarm12.validate_hypothesis(duplicate,p,'Bielik'))
    def test_observer_status(self):
        import alarm12,pathlib,tempfile,sqlite3
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);(root/'diagnostics').mkdir()
            self.assertEqual(alarm12.observer_versions(root,'a').status,'missing_file')
            f=root/'diagnostics'/'health.sqlite'
            db=sqlite3.connect(f);db.execute('create table evolution(run)');db.commit();db.close()
            self.assertEqual(alarm12.observer_versions(root,'a').status,'schema')
            f.unlink();f.write_text('not a database')
            self.assertEqual(alarm12.observer_versions(root,'a').status,'read_error')
    def test_repeat_episode_keeps_raw_keys(self):
        for i in range(20):self.add(i,[2,0,0,0] if i%2 else [0,2,0,0])
        for i in range(20,25):self.add(i,[1,1,0,0],3)
        z=self.view()
        self.assertEqual([x['number'] for x in z['extra']],list(range(21,26)))
        self.assertEqual([e['windows'] for e in z['episodes'] if e['key']=='relation'],[list(range(21,26))])
        self.assertEqual(z['points'][-1]['pairs'][0]['reference_age_windows'],5)
        self.assertTrue(z['points'][-1]['pairs'][0]['retained'])

    def test_seed_exact_against_forward_replay(self):
        import alarm12,random,datetime,json
        r=random.Random(15)
        start=datetime.datetime(2026,1,1,tzinfo=datetime.timezone.utc)
        now=start
        for i in range(260):
            if i==70:now+=datetime.timedelta(seconds=200)
            # Mixture of random independent gaps, long quiet history and sustained activity.
            counts=[r.randrange(3) if i<80 else 0 if i<145 else int(j<2) for j in range(4)]
            if 145<=i<170:counts=[int(i%2==j) for j in range(4)]
            cc=[dict(ok=True,gap=False,more=False,count=v,groups={}) for v in counts]
            if i<80 and i%9==0:cc[3]['gap']=True
            self.db.execute('insert into cycles values(?,?,?,?,?,?)',(i,now.isoformat(),json.dumps(cc),'{}','{}','{}'))
            now+=datetime.timedelta(seconds=60)
        for through in (0,1,25,70,71,100,150,180,220,260):
            expected={};last=None
            for i,utc,ch in self.db.execute('select i,utc,channels from cycles where i<? order by i',(through,)):
                stamp=datetime.datetime.fromisoformat(utc);n=i+1
                broken=last is not None and (n!=last[0]+1 or not 0<(stamp-last[1]).total_seconds()<=90)
                alarm12.pair_context(expected,n,[c['count'] if alarm12.complete(c) else None for c in json.loads(ch)],broken)
                last=n,stamp
            actual,seen=alarm12.seed_pairs(self.db,through)
            self.assertEqual(last,seen)
            self.assertEqual({k:list(v.rows) for k,v in expected.items()},{k:list(v.rows) for k,v in actual.items()})
