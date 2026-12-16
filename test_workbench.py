from pathlib import Path
import tempfile,unittest,sqlite3
from unittest.mock import patch
import monitor3, advice3, observe5
from test_guard import snapshot

def source(path):
    return Path(__file__).with_name(path).read_text(encoding="utf-8")

class Workbench(unittest.TestCase):
    def test_case_route_ambiguity(self):
        self.assertNotIn("FirstOrDefault(v=>v.number==number)",source("Alert.cs"))
        self.assertNotIn("FirstOrDefault(s=>s.number==p.number",source("Hunter.cs"))
        self.assertIn("CaseKey(batch.run,chosen)!=activeId",source("Alert.cs"))

    def test_stop_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'STOP').write_text('stop')
            with patch.object(monitor3,'ROOT',root),patch('sys.argv',['monitor3.py']):
                monitor3.main()
            self.assertTrue((root/'STOP').is_file())
            self.assertFalse((root/'runs/last.txt').exists())
        self.assertNotIn("StartWeb();UpdateRows();ResumeFeeds()",source("Join.cs"))
        self.assertIn("AllowAutomaticStart",source("Los.cs"))

    def test_freshness_contract(self):
        from evidence import fresh
        for age,expected in [(124,True),(125,True),(126,False),(-1,False),(None,False)]:
            self.assertEqual(fresh(age,1,True),expected)
            self.assertEqual(fresh(1,age,True),expected)
        self.assertFalse(fresh(1,1,False))
        self.assertIn("Fresh(",source("Los.cs"))

    def test_draft_navigation(self):
        self.assertIn("RestoreDraft(",source("Live.cs"))
        self.assertIn("HasProjectDraft",source("Alert.cs"))

    def test_feed_apply_atomic(self):
        block=source("Live.cs").split("void ApplyFeed(){")[1].split("void RenderFeeds()")[0]
        self.assertLess(block.index('Save("sources.json"'),block.index("x.Cursor=-1"))
        self.assertIn("File.ReadAllText(dest)",source("Studio.cs"))

    def test_recovery_consistency(self):
        def replay(times,ids=(1,2,3)):
            c=snapshot()
            c[3].update(ok=False,gap=True)
            data=advice3.build(c,{},lambda *a: {},sample=(0,0))
            for i,t in zip(ids,times):
                data=advice3.build(snapshot(),data,lambda *a:{},sample=(i,t))
            return data['issues'][0]['restored']
        self.assertEqual(replay([60,160,220]),2)
        self.assertEqual(replay([60,150,210]),3)
        self.assertEqual(replay([60,60,120]),2)
        self.assertEqual(replay([60,120,180],(1,3,4)),2)

    def test_graph_history_context(self):
        self.assertIn('RequiredHistory',source('Logic.cs'))
        self.assertIn('HiddenRows',source('Studio.cs'))

    def test_session_identity(self):
        self.assertIn('monitor_sha256',source('monitor3.py'))
        self.assertIn('build-manifest.json',source('monitor3.py'))

    def test_joint_goal_budget(self):
        self.assertIn('JointPlan(',source('Coverage.cs'))

    def test_interval_evidence(self):
        from evidence import interval
        entries=[dict(utc=t,**{'from':t-5},state='OK',count=str(n),cursor=c,pace=5) for t,n,c in [(4,30,30),(9,2,32),(14,0,32)]]
        a=interval(entries,0,15)
        self.assertEqual((a['last'],a['inner'],a['edge']),(0,2,30))
        self.assertIsNone(interval([dict(entries[-1],state='brak')],0,15)['inner'])
        self.assertIsNone(interval([dict(entries[1],cursor=30),entries[0]],0,15)['inner'])
        self.assertIsNone(interval([dict(entries[-1],**{'from':None})],0,15)['inner'])

    def test_asof_no_future(self):
        from evidence import interval
        row=dict(utc=12,**{'from':4},state='OK',count='7',cursor=7,pace=10,run='a',available=30)
        self.assertIsNone(interval([row],0,15,'a')['inner'])
        self.assertIsNone(interval([row],0,35,'b')['inner'])
        self.assertEqual(interval([dict(row,available=14)],0,15,'a')['inner'],7)


class Prediction(unittest.TestCase):
    def test_prefix_invariance(self):
        from evidence import Explorer
        def replay(n):
            model=Explorer()
            return [model.step(i,i*60,[1,i%2,0,1]) for i in range(n)]
        self.assertEqual(replay(44),replay(70)[:44])
        self.assertTrue(all(v['last'] is None or v['last']<i for i,v in enumerate(replay(60))))
    def test_shared_evidence(self):
        from evidence import Explorer
        def sample(last):
            model=Explorer()
            for i in range(25):model.step(i,i*60,[1,0,0,0])
            return model.step(25,1500,last)
        def pair(x):return [r for r in x['signals'] if r['inputs']==[0,1]]
        a=sample([1,1,1,0]);b=sample([1,1,None,0])
        self.assertTrue(pair(a))
        self.assertEqual(pair(a),pair(b))
        self.assertFalse(pair(sample([1,None,1,0])))
        self.assertFalse(a['learn'])
    def test_feature_collisions(self):
        from evidence import signature,collision_bound
        a=snapshot();b=snapshot()
        b[1].update(count=180,groups={'501/4':180})
        self.assertEqual(monitor3.signals(a),monitor3.signals(b))
        self.assertNotEqual(signature([['OK',s['count'],s['groups']] for s in a]),signature([['OK',s['count'],s['groups']] for s in b]))
        self.assertEqual(collision_bound([((0,0),'agent'),((0,0),'person')]),(1,2))
    def test_reference_rollback(self):
        from evidence import Archive
        book=Archive()
        for i in [3,5]:book.commit('run',i,[i-2,i-1])
        book.restore('run',1)
        self.assertEqual(book.revisions[-1][2],book.revisions[0][2])
        self.assertEqual(len(book.revisions),3)
        with self.assertRaises(ValueError):book.restore('other',2)
        with self.assertRaises(ValueError):book.commit('run',8,[7,8])
    def test_advice_outcome_and_reuse(self):
        c=snapshot();c[3].update(ok=False,gap=True,category='denied')
        state={};origins=[]
        for i in range(15):
            state=advice3.build(c,state,lambda *a:dict(code='unknown'),sample=(i,i*60),run='first',revision=1)
            row=state['issues'][0];origins.append(row['origin'])
        self.assertEqual(len(set(origins)),1)
        self.assertEqual(row['presentations'],15)
        self.assertIsNone(row['effect'])
        self.assertNotEqual(origins[0],advice3.build(c,state,lambda *a:{},run='second')['issues'][0]['origin'])
    def test_goal_coverage(self):
        from evidence import interval,cycle_state
        self.assertIsNone(interval([],0,60)['inner'])
        self.assertEqual(cycle_state(1,None,False,23,21),'ucięty')
        self.assertEqual(cycle_state(1,None,True,23,21),'bez potwierdzenia')
        self.assertEqual(cycle_state(1,2,True,23,21),'zamknięty')
        self.assertEqual(cycle_state(1,22,True,23,21),'spóźniony')

class CounterExamples(unittest.TestCase):
    def test_delivery_lag_is_not_duration(self):
        from evidence import corrected
        sample=(3,4,4,True,93,60,0)
        self.assertEqual(corrected(sample,45),0)
        self.assertEqual(corrected(sample,75),1)
        self.assertIsNone(corrected(sample,None))
        self.assertIsNone(corrected(sample,102))
        self.assertIsNone(corrected((3,4,None,False,93,60,None),45))
    def test_blind_limits(self):
        from validate_replay import rates
        self.assertIsNone(rates([0,5,0,0,2,0])['recall'])
        self.assertEqual(rates([0,5,0,0,2,0])['missed'],1)
        self.assertIsNone(rates([0,0,0,0,0,0])['coverage'])
    def test_cost_of_missing_answer(self):
        from evidence import evaluate
        for bit in (True,False):
            sample=(0,3,None,bit,73,60,0)
            self.assertIsNone(evaluate(sample,'E',[]))
            self.assertEqual(evaluate(sample,'D',[]),1)
    def test_incomplete_is_not_a_zero(self):
        from evidence import Explorer
        def replay():
            e=Explorer()
            for i in range(20):e.step(i,i*60,[1,0,0,0])
            return e
        full=replay().step(20,1200,[1,0,0,0])
        gap=replay().step(20,1200,[1,None,0,0])
        self.assertTrue(full['learn'])
        self.assertFalse(gap['learn'])
        self.assertTrue(any(x['unavailable'] for x in gap['candidates']))
    def test_restart_discards_reference(self):
        from evidence import Explorer
        e=Explorer()
        for i in range(21):e.step(i,i*60,[0,0,0,0],'a')
        self.assertEqual(e.step(21,1260,[1,0,0,0],'b')['support'],0)
    def test_no_lag_over_unknown_gap(self):
        from evidence import Explorer
        e=Explorer()
        for i in range(21):e.step(i,i*60,[1,0,0,0])
        e.step(21,1260,[0,0,0,None])
        v=e.step(22,1320,[0,1,1,0])
        self.assertFalse(any(q.get('lag')==1 for q in v['signals']))
    def test_conflicting_model_claim(self):
        from review_fixture import unique
        with self.assertRaises(ValueError):unique([('verdict','equal'),('verdict','different')])
    def test_integrity_of_session(self):
        import hashlib
        with tempfile.TemporaryDirectory() as dest, patch.object(monitor3,'ROOT',Path(dest)):
            self.assertIsNone(monitor3.provenance()['build'])
            data={'dirty':False,'ui_version':'sample','source_commit':'test','engine':{'monitor3.py':'x'}}
            path=Path(dest)/'build-manifest.json'
            path.write_text(monitor3.encode(data))
            self.assertIsNone(monitor3.provenance()['build'])
            data['engine']['monitor3.py']=hashlib.sha256(Path(monitor3.__file__).read_bytes()).hexdigest().upper()
            path.write_text(monitor3.encode(data))
            self.assertEqual(monitor3.provenance()['build'],'sample')

    def test_resume_failure_preserves_pause(self):
        import types
        fake=types.SimpleNamespace(locking=lambda *args:None,LK_NBLCK=1)
        with tempfile.TemporaryDirectory() as tmp,patch.object(monitor3,'ROOT',Path(tmp)),patch.dict('sys.modules',msvcrt=fake):
            stop=Path(tmp)/'STOP'
            stop.write_text('paused')
            with patch('sys.argv',['monitor3.py','--resume']),patch.object(monitor3,'publish',side_effect=OSError('full')),patch.object(monitor3,'cycle') as cycle:
                with self.assertRaises(OSError):monitor3.main()
                self.assertTrue(stop.is_file())
                cycle.assert_not_called()

    def test_resume_keeps_deadline(self):
        import types,contextlib,io
        fake=types.SimpleNamespace(locking=lambda *a:None,LK_NBLCK=1)
        with tempfile.TemporaryDirectory() as tmp,patch.object(monitor3,'ROOT',Path(tmp)),patch.dict('sys.modules',msvcrt=fake):
            run=Path(tmp)/'runs'/'20000101T000000000000Z'
            run.mkdir(parents=True)
            (run.parent/'last.txt').write_text(run.name)
            stop=Path(tmp)/'STOP'
            stop.touch()
            with contextlib.closing(sqlite3.connect(run/'data.sqlite')) as db:
                monitor3.init(db)
                with db:db.execute('insert into config values(1,10,20)')
            with patch('sys.argv',['monitor3.py','--resume']),patch.object(monitor3,'cycle') as cycle,contextlib.redirect_stdout(io.StringIO()):
                monitor3.main()
            self.assertTrue(stop.is_file())
            cycle.assert_not_called()
            with contextlib.closing(sqlite3.connect(run/'data.sqlite')) as db:
                self.assertEqual(db.execute('select start,deadline from config').fetchone(),(10,20))

    def test_feed_publish_after_append(self):
        self.assertIn('CommitBatch(',source('Live.cs'))
        self.assertIn('cursor after write failure',source('Join.cs'))

    def test_training_no_cross_gap(self):
        from evidence import Explorer
        e=Explorer()
        for i in range(25):
            e.step(2*i,120*i,[1,0,0,0])
            e.step(2*i+1,120*i+60,[1,0,0,0],blocked=True)
        last=e.step(50,3000,[1,1,1,1])
        self.assertTrue(last['candidates'])
        self.assertFalse(any(q['lag']==1 for q in last['candidates']))

    def test_unknown_record_is_not_observed(self):
        from evidence import interval
        v=dict(utc=10,pace=60,available=11,session='s',cursor=10,
               state='OK',count=1,run='a')
        v['from']=3
        for bad in [True,-1,None,0.5,'x']:
            self.assertIsNone(interval([dict(v,count=bad)],0,30,'a')['inner'])
        self.assertEqual(interval([dict(v,count='1',pace='60')],0,30,'a')['inner'],1)

    def test_independent_receipt(self):
        from evidence import corroborate
        missing=(None,2,None,False,73,60,None)
        self.assertIsNone(corroborate(missing,None,None))
        self.assertIsNone(corroborate(missing,None,(3,80)))
        self.assertEqual(corroborate(missing,None,(2,48)),0)
        self.assertEqual(corroborate(missing,None,(3,48)),1)
        full=(1,2,2,True,73,60,0)
        self.assertIsNone(corroborate(full,48,(3,48)))
        self.assertIsNone(corroborate(full,48,(2,61)))
        self.assertEqual(corroborate(full,48,(2,49)),0)

    def test_scope_identity(self):
        import scope3
        run='20000101T000000000000Z'
        other='20000102T000000000000Z'
        with tempfile.TemporaryDirectory() as root:
            folder=Path(root)/'runs';folder.mkdir()
            for code in (run,other):
                (folder/code).mkdir()
                (folder/code/'data.sqlite').touch()
            pointer=folder/'last.txt'
            pointer.write_text(run)
            self.assertEqual(scope3.scope_target(folder,run,True).parent.name,run)
            pointer.write_text(other)
            for x in (run,None,''):
                with self.assertRaises(ValueError):scope3.scope_target(folder,x,True)
            self.assertEqual(scope3.scope_target(folder,None,False).parent.name,other)

    def test_help_every_route(self):
        import re
        titles=re.search(r'labels9=\{(.*?)\}',source('Navigation.cs'))[1]
        headings=[x[3:] for x in source('PODRECZNIK.txt').splitlines() if x.startswith('## ')]
        routes=re.findall(r'"([^"]+)"',titles)
        self.assertEqual(len(routes),18)
        for route in routes:
            self.assertTrue(any(x.startswith(route) for x in headings),route)

    def test_replica_correlated_missingness(self):
        from receipt_trial import compare
        x=compare(1000,888,False)
        y=compare(1000,888,True)
        self.assertEqual((x['inputs'],x['G']),(y['inputs'],y['G']))
        self.assertLess(y['receipt_count'],x['receipt_count'])
        self.assertLess(y['H']['coverage'],x['H']['coverage'])

    def test_explicit_monitor_resume_contract(self):
        src=source("Bound.cs")
        self.assertIn("MonitorArguments(",src)
        self.assertIn(" --resume",src)
        self.assertIn("LiveState(",src)
        self.assertIn("LiveState(",source("Alert.cs"))
        self.assertIn("MonitorArguments(",source("Join.cs"))

    def test_scored_forecast_has_counterfactual(self):
        from evidence import forecast_audit
        rows=[(1,dict(states=[1,0,0,0])),
              (2,dict(states=[0,0,0,0],prediction={'match':True})),
              (3,dict(states=[None,0,0,0],prediction={'match':None})),
              (4,dict(states=[0,1,0,0],prediction={'match':False}))]
        scores=[v['comparison'] for j,v in forecast_audit(rows)]
        self.assertEqual(scores[0]['n'],0)
        self.assertEqual(scores[1]['missing'],0)
        self.assertEqual(scores[2]['missing'],1)
        self.assertEqual(scores[3],dict(n=2,hits=1,quiet=1,active=1,active_hits=0,missing=1,skipped=1))
        self.assertEqual(scores[:2],[v['comparison'] for j,v in forecast_audit(rows[:2])])

class Blind(unittest.TestCase):
    def test_equal_observations(self):
        import audit_validation as v
        result=v.control()
        self.assertEqual(result['impossible'],[72,96])
        self.assertEqual(result['blind_abstained'],96)
        self.assertEqual(result['matched'],96)
        self.assertTrue(all(row[-1]==24 for row in result['blind']))
    def test_cutoff_protects_future(self):
        from audit_validation import freeze
        with self.assertRaises(ValueError):freeze([dict(at=60,available=61,counts=[1,2,3,4])],'v')
        with self.assertRaises(ValueError):freeze([dict(at=60,available=59,counts=[1,2,3,4],label='agent')],'v')
    def test_audit_no_timing_only(self):
        import audit_validation as v
        row=v.example(0)
        record=dict(row,actor='agent',phase='verified',origin='observer2')
        self.assertIsNone(v.link(row,[dict(record,operation='other')]))
        self.assertIsNone(v.link(row,[dict(record,run='other')]))
        self.assertIsNone(v.link(row,[dict(record,at=800)]))
        self.assertIsNone(v.link(row,[dict(record,origin='model')]))
        self.assertIsNone(v.link(row,[dict(record,phase='planned')]))
        self.assertIsNone(v.link(row,[dict(record,result='other')]))
        self.assertIsNone(v.link(row,[record,record]))
        self.assertEqual(v.link(row,[record]),'agent')
    def test_snapshot_digest(self):
        import audit_validation as v
        result=v.freeze([dict(at=60,available=59,counts=[1,2,3,4])],'v')
        v.verify(result,result['sha256'])
        original=result['sha256']
        result['prediction'][0]='script'
        with self.assertRaises(ValueError):v.verify(result,original)
