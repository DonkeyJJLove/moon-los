"""Private development controls using artificial data only."""
import copy
import itertools
import sqlite3
import unittest
from audit_validation import digest
import participation as a
from qualify_actor import score
import study_consumption as pairs


class Composition(unittest.TestCase):
    def setUp(self):
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        pairs.setup(db)
        self.row,self.events=pairs.operation(0,['p0','p1'],db,'summary')
        self.reg=dict(pairs.REGISTRY,person0='person')

    def frozen(self,events):
        return a.lock([self.row],events,self.reg,digest([[self.row],self.reg]))

    def decide(self,events):
        return self.frozen(events)['decisions'][0]

    def test_script_agent_is_not_human_collaboration(self):
        r=self.decide(self.events)
        self.assertIsNone(r['answer'])
        self.assertEqual(r['roles'],['agent','script'])
        self.assertIs(r['ai_used'],True)

    def test_all_subsets_and_unused_outputs(self):
        p,q,w,r=self.events
        outputs=[p,q,dict(p,call='h',source='person0')]
        for flags in itertools.product((False,True),repeat=3):
            used=[o for flag,o in zip(flags,outputs) if flag]
            roles=sorted(self.reg[x['source']] for x in used)
            entry=dict(w,uses=[[o['call'],o['value']] for o in used])
            res=self.decide(outputs+([entry,dict(r,record=a.write_id(entry))] if used else []))
            self.assertEqual(res['roles'],roles)
            self.assertIs(res['ai_used'],('agent' in roles) if roles else None)
            expected=roles[0] if len(roles)==1 else 'mixed' if {'agent','person'}<=set(roles) else None
            self.assertEqual(res['answer'],expected)

    def test_ai_score_independent_of_actor_abstention(self):
        b=self.frozen(self.events)
        truth=[dict(run=self.row['run'],operation=self.row['operation'],actor='agent',judge='external')]
        result=score(b,b['sha256'],truth,'external')
        self.assertEqual(result['actor_matrix'][2][4],1)
        self.assertEqual(result['ai']['matrix'],[1,0,0,0,0,0])

    def test_retry_or_conflict(self):
        original=self.events
        self.assertEqual(self.decide(original+original[2:]),self.decide(original))
        self.assertIsNone(self.decide(original+[dict(original[2],effect='0'*64)])['ai_used'])

    def test_ambiguous_time(self):
        for i in [0,-1]:
            events=copy.deepcopy(self.events)
            events[i]['at']=events[2]['at']
            self.assertIsNone(self.decide(events)['answer'])

    def test_wrong_operation(self):
        self.assertIsNone(a.classify(self.row,[dict(e,operation='other') for e in self.events],self.reg)['answer'])

    def test_strict_transition_and_attestation(self):
        descriptor=dict(self.row,policy='R1',effect='compare-readback')
        reg=dict(self.reg)
        binding={'policy':'R1','next_generation':self.row['generation']+1,
                 'complete':True,'committed':True}
        events=copy.deepcopy(self.events)
        events[2].update(binding)
        events[3].update(binding)
        events[3]['record']=a.write_id(events[2])
        def decide(trace):
            return a.lock_transitions([descriptor],trace,reg,digest([[descriptor],reg]))['decisions'][0]
        self.assertIs(decide(events)['ai_used'], True)
        for k,bad in [('policy','R2'),('next_generation',0),('complete',False),('committed',False)]:
            v=copy.deepcopy(events)
            v[2][k]=v[3][k]=bad
            v[3]['record']=a.write_id(v[2])
            self.assertIsNone(decide(v)['ai_used'])
        altered=copy.deepcopy(events)
        altered[3]['effect']='f'*64
        self.assertIsNone(decide(altered)['ai_used'])
        self.assertEqual(decide(events+[dict(events[3],available=99999)]),decide(events))

    def test_binary_unsupported_class_label(self):
        b=self.frozen(self.events)
        t=[dict(run=self.row['run'],operation=self.row['operation'],roles=['agent','script'],judge='external')]
        result=score(b,b['sha256'],t,'external')
        self.assertEqual(result['outside_taxonomy'],1)
        self.assertEqual(result['ai']['matrix'],[1,0,0,0,0,0])
        self.assertEqual(sum(sum(row) for row in result['actor_matrix']),0)

class Cutoffs(unittest.TestCase):
    def test_loss_of_both_markers(self):
        from study_loss import predict, OFF
        start=[(j,j,name) for j,name in enumerate(OFF,1)]
        incoming=start+[(5,5,'request'),(6,6,'ready')]
        self.assertIs(predict(start,6,'sequence'),False)
        self.assertIsNone(predict(start,6,'checkpoint',6))
        self.assertIsNone(predict(start,6,'checkpoint'))
        self.assertIs(predict(incoming,6,'checkpoint',6),True)
        self.assertIsNone(predict(incoming,5,'checkpoint',5))
        self.assertIsNone(predict(incoming,6,'checkpoint',4))
        self.assertIsNone(predict(incoming,6+259201,'checkpoint',6))
        self.assertIs(predict(incoming,4,'checkpoint',4),False)

class Integrity(unittest.TestCase):
    def write(self,db,change):
        from test_guard import m, gate, snapshot
        from scope3 import MODELS
        c=snapshot()
        h=m.signals(c)
        a={r:dict(host=0,model=v,protocol='ordered-v2',host_row=0) for r,v in MODELS.items()}
        change(c,h,a)
        with db:
            db.execute('insert into cycles values(0,?,?,?,?,?)',(m.stamp(),m.encode(c),m.encode(h),'{}',m.encode(a)))
        for _ in range(2):gate.commit_current(db,0)

    def test_strict_gate_and_independent_reader(self):
        from test_guard import m,gate
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from contextlib import closing
        for change in (lambda c,h,a:c[0].update(ok=1),
                       lambda c,h,a:c[1].update(gap=0),
                       lambda c,h,a:c[2].update(more=''),
                       lambda c,h,a:c[3].update(count=3),
                       lambda c,h,a:h.update(errors=False),
                       lambda c,h,a:a['Bielik'].update(host_row=False),
                       lambda c,h,a:a['GPT-OSS'].update(protocol='unknown'),
                       lambda c,h,a:a['Bielik'].update(host_row=1),
                       lambda c,h,a:a['GPT-OSS'].update(model='other'),
                       None):
            with self.subTest(case=change),TemporaryDirectory() as td:
                p=Path(td)/'test.sqlite'
                with closing(sqlite3.connect(p)) as db:
                    m.init(db)
                    gate.prepare(db)
                    self.write(db,change or (lambda *args:None))
                with closing(sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)) as reader:
                    reader.execute('pragma query_only=ON')
                    self.assertEqual(reader.execute('select decision,kind,rev from actions join bindings using(i) left join notes using(i)').fetchall(),
                                     [('HOLD',None,1)] if change else [('ALLOW','summary',1)])

    def test_u1_requires_opt_in_and_stays_with_trial(self):
        from test_guard import m
        with sqlite3.connect(':memory:') as db:
            self.addCleanup(db.close)
            m.init(db)
            o={}
            m.configure_usage(db,o,True,{})
            self.assertNotIn('usage',o)
            m.configure_usage(db,o,False,{'MOON_USAGE_RESEARCH':'1'})
            self.assertNotIn('usage',o)
            m.configure_usage(db,o,True,{'MOON_USAGE_RESEARCH':'1'})
            self.assertEqual(o,{'usage':'U1'})
            another={}
            m.configure_usage(db,another,False,{})
            self.assertEqual(o,another)

class Receipts(unittest.TestCase):
    def test_exact_repetition_after_reopen(self):
        import evidence
        from test_qualification import Availability
        line,receipt=Availability().sample()
        seq=list(evidence.committed_rows([line,receipt,line,receipt]))
        self.assertEqual(len(seq),1)

    def test_two_files_conflict_and_legacy(self):
        import evidence,json,hashlib
        from test_qualification import Availability
        line,receipt=Availability().sample()
        seen={};errors=[0]
        self.assertEqual(len(list(evidence.committed_rows([line,receipt],errors,seen))),1)
        self.assertFalse(list(evidence.committed_rows([line,receipt],errors,seen)))
        self.assertEqual(errors,[0])
        modified=json.dumps(dict(json.loads(line),count='7'))
        other=json.dumps(dict(json.loads(receipt),sha256=hashlib.sha256(modified.encode()).hexdigest()))
        self.assertFalse(list(evidence.committed_rows([modified,other],errors,seen)))
        self.assertEqual(errors,[1])
        old=json.loads(line)
        del old['batch']
        row=list(evidence.committed_rows([json.dumps(old)],errors,seen))[0]
        self.assertFalse(row['confirmed'])

    def test_ambiguous_time_and_count_changed(self):
        import evidence,json,hashlib
        from test_qualification import Availability
        line,receipt=Availability().sample()
        for bad in (line[:-1]+', "count": "4"}',json.dumps(dict(json.loads(line),ids={'1/3':2}))):
            marker=json.dumps(dict(json.loads(receipt),sha256=hashlib.sha256(bad.encode()).hexdigest()))
            self.assertFalse(list(evidence.committed_rows([bad,marker])))

class PackageBarrier(unittest.TestCase):
    def test_wal_rollback_inspection_leaves_no_files_and_refuses_hot_history(self):
        import check_package as package
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from contextlib import closing
        with TemporaryDirectory() as td:
            p=Path(td)
            db=p/'runs'/'sample'/'data.sqlite'
            db.parent.mkdir(parents=True)
            with closing(sqlite3.connect(db)) as w:
                self.assertEqual(w.execute('pragma journal_mode=wal').fetchone()[0],'wal')
                w.executescript('create table cycles(i integer primary key);create table usage_v1(i integer);')
            snap=lambda:{path.name:path.read_bytes() for path in db.parent.iterdir()}
            old=snap()
            self.assertEqual(package.rollback_barriers(p,15),['usage'])
            self.assertEqual(snap(),old)
            for ext in ('-wal','-shm','-journal'):
                path=db.with_name(db.name+ext)
                path.write_bytes(b'pending')
                state=snap()
                self.assertEqual(package.rollback_barriers(p,15),['busy-history'])
                self.assertEqual(snap(),state)
                path.unlink()

    def test_isolated_rollback_refusal_is_read_only(self):
        import check_package as package
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from contextlib import closing
        with TemporaryDirectory() as td:
            p=Path(td)
            db=p/'runs'/'sample'/'data.sqlite';db.parent.mkdir(parents=True)
            with closing(sqlite3.connect(db)) as w:
                w.executescript('create table cycles(i integer primary key);insert into cycles values(1);create table usage_v1(i integer primary key);')
            case=p/'diagnostics'/'cases'/'entry.json';case.parent.mkdir(parents=True)
            case.write_text('{"schema":1,"id":"example"}')
            hist=p/'diagnostics'/'references'/'test'/'entry.json';hist.parent.mkdir(parents=True)
            hist.write_text('{"schema":1}')
            snap=lambda:{path.relative_to(p):path.read_bytes() for path in p.rglob('*') if path.is_file()}
            old=snap()
            self.assertEqual(set(package.rollback_barriers(p,15)),{'case-schema','references','usage'})
            self.assertEqual(snap(),old)
            self.assertEqual(package.rollback_barriers(p,16),[])
            case.write_text('{"schema":true}')
            self.assertIn('case-schema',package.rollback_barriers(p,16))
            hist.write_text('{"schema":2}')
            self.assertIn('references',package.rollback_barriers(p,16))
            case.write_text('{')
            self.assertRaises(ValueError,package.rollback_barriers,p,16)
            self.assertRaises(ValueError,package.rollback_barriers,p,17)

    def test_reader_modes_are_mutually_exclusive(self):
        import check_package as package
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as td:
            p=Path(td)
            active=p/'previous';active.write_bytes(b'old')
            other=p/'SecurityCounts.exe';other.write_bytes(b'new')
            pin=p/'ReaderPin.cs'
            sha=package.fingerprint
            old=sha(active);new=sha(other)
            meta=dict(reader_binary_sha256=new,reader_sha256=old,reader_mode='retain-installed')
            pin.write_text('static class ReaderPin { public const string Sha256="'+old+'"; }')
            package.verify_reader(p,meta,active)
            self.assertRaises(ValueError,package.verify_reader,p,meta,None)
            active.write_bytes(b'changed')
            self.assertRaises(ValueError,package.verify_reader,p,meta,active)
            fresh=dict(meta,reader_mode='new-reader',reader_sha256=new)
            self.assertRaises(ValueError,package.verify_reader,p,fresh,None)
            pin.write_text(pin.read_text().replace(old,new))
            package.verify_reader(p,fresh,None)
            self.assertRaises(ValueError,package.verify_reader,p,fresh,active)

class TimeAndFamilies(unittest.TestCase):
    def test_refit_without_target_component(self):
        from study_release16 import plans, predict
        a,b,c=(0,'1/2'),(1,'2/3'),(3,'3/4')
        h=[frozenset(([a,b] if n%2 else [])+([c] if n%3==0 else [])) for n in range(60)]
        g=plans(h)[a]
        self.assertIn(b,g['family'])
        self.assertEqual(predict(g,{b},'family'),predict(g,{a},'family'))
        self.assertLess(predict(g,set(),'G'),predict(g,{b},'G'))
        self.assertEqual(predict(g,{b,c},'G'),predict(g,{b,c,a},'G'))

    def test_history_capacity(self):
        from study_release16 import plans
        import semantics
        for n in [24,25,128,129]:
            h=[frozenset((0,str(i)+'/1') for i in range(n))]*20
            if n==129:self.assertRaises(ValueError,plans,h)
            else:self.assertEqual(len(plans(h)),n)
            rows=[(k,None,x) for k,x in enumerate(h)]
            self.assertEqual(semantics.fit_groups(rows) is None,n>24)

    def test_pending_prediction_does_not_read_target(self):
        from study_release16 import next_guess
        rows=[(n,(n%2,0,0,0),frozenset()) for n in range(1,21)]
        left=next_guess(20,True,rows)
        self.assertEqual(left['for'],21)
        self.assertIsNotNone(left['h4'])
        self.assertIsNone(next_guess(21,False,rows)['h4'])
        self.assertRaises(ValueError,next_guess,19,True,rows)
        rows.append((21,(0,0,0,1),frozenset()))
        self.assertEqual(left,next_guess(20,True,rows[:-1]))

class WriterState(unittest.TestCase):
    def test_partial_cycle_and_readback_file(self):
        from contextlib import closing
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from pathlib import Path
        import json
        from test_guard import m,gate,snapshot
        from scope3 import MODELS
        with TemporaryDirectory() as td:
            p=Path(td)/'data.sqlite'
            report=Path(td)/'report.json'
            cases=24
            with closing(sqlite3.connect(p)) as db:
                m.init(db)
                gate.prepare(db)
                db.execute('insert into config values(1,1,9999999999)')
                o=dict(session='a'*32)
                m.configure_usage(db,o,True,{'MOON_USAGE_RESEARCH':'1'})
                db.commit()
                def read_mid():
                    with closing(sqlite3.connect(p.as_uri()+'?mode=ro',uri=True)) as reader:
                        reader.execute('begin')
                        state=m.summary(reader)
                        self.assertEqual(state['pending'],[i+1])
                        self.assertEqual(state['answered_windows'],i)
                        self.assertEqual(state['alerts'],0)
                        self.assertEqual(len(state['latest']),min(i,15))
                        m.publish(report,state)
                def answer(port,payload):
                    name=next(k for k in m.MODELS if port==m.MODELS[k])
                    return dict(model=MODELS[name],protocol='ordered-v2',host_row=0,host=0,lab=0)
                with (patch.object(m,'collect',lambda _:snapshot()),patch.object(m,'classify',answer),
                      gate.receipt_reader(p) as check):
                    for i in range(cases):
                        m.cycle(db,o,on_collected=read_mid)
                        self.assertEqual(json.loads(report.read_text('utf8'))['pending'],[i+1])
                        gate.commit_current(db,i)
                        self.assertEqual(check(i,gate.identity(db,i)),'linked')
                        self.assertEqual(gate.verify_saved(p,i,gate.identity(db,i)),'linked')
                    with patch.object(json,'loads',wraps=json.loads) as decodes:
                        self.assertEqual(check(0,gate.identity(db,0)),'linked')
                        self.assertEqual(decodes.call_count,3)
                    old_proof=db.execute("select proof from usage_v1 where i=0").fetchone()[0]
                    with db:db.execute("update usage_v1 set proof='wrong' where i=0")
                    self.assertRaises(ValueError,check,0,gate.identity(db,0))
                    with db:db.execute("update usage_v1 set proof=? where i=0",(old_proof,))
                    with db:db.execute("update notes set kind='review' where i=0")
                    self.assertRaises(ValueError,check,0,gate.identity(db,0))
                    with db:db.execute("update notes set kind='summary' where i=0")
                    self.assertEqual(check(0,gate.identity(db,0)),'linked')
                    out=m.summary(db)
                    self.assertEqual((out['pending'],out['answered_windows']),([],i+1))
                    m.publish(report,out)
                self.assertEqual(db.execute('pragma integrity_check').fetchone()[0],'ok')
                self.assertEqual(db.execute('select count(*) from notes').fetchone()[0],cases)
                self.assertRaises(ValueError,gate.verify_saved,p,0,'other')
                with db:db.execute("update notes set kind='review' where i=0")
                self.assertRaises(ValueError,gate.verify_saved,p,0,gate.identity(db,0))
            self.assertEqual(json.loads(report.read_text('utf8'))['samples'],cases)

    def test_six_steps_synthetic_monitor_windows(self):
        import sys
        import os
        import json
        from contextlib import closing,redirect_stdout
        from io import StringIO
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from test_guard import m,gate,snapshot
        from scope3 import MODELS
        if sys.platform!='win32':self.skipTest('Windows file lock')
        calls=[]
        send=m.publish
        def snapshot_report(p,x):
            send(p,x)
            calls.append(json.loads(p.read_text('utf8')))
        def answer(port,payload):
            role=next(n for n,v in m.MODELS.items() if v==port)
            lab=next((k for k,x,y in payload['lab'] if x!=y and y is not None),-1 if any(y is None for k,x,y in payload['lab']) else 0)
            return dict(model=MODELS[role],protocol='ordered-v2',host_row=0,host=0,lab=lab)
        with (TemporaryDirectory() as td,patch.object(m,'ROOT',Path(td)),
              patch.object(m,'collect',lambda _:snapshot()),patch.object(m,'classify',answer),
              patch.object(m,'publish',snapshot_report),patch.object(gate.advisor,'run',return_value={'time':'test','issues':[]}),
              patch.dict(os.environ,{'MOON_USAGE_RESEARCH':'1'}),patch.object(sys,'argv',['monitor3.py','--smoke']),
              redirect_stdout(StringIO())):
            stop=Path(td)/'STOP'
            stop.write_bytes(b'preserve')
            m.main()
            folder=Path(td)/'validation'
            run=folder/(folder/'last.txt').read_text()
            self.assertTrue((run/'DONE').is_file())
            self.assertEqual(stop.read_bytes(),b'preserve')
            self.assertEqual([x['pending'][0] for x in calls if x['pending']],list(range(1,7)))
            self.assertEqual(calls[-1]['status'],'completed')
            self.assertEqual(calls[-1]['answered_windows'],6)
            self.assertTrue(all('error' not in x['agents'] for x in calls))
            with closing(sqlite3.connect((run/'data.sqlite').as_uri()+'?mode=ro',uri=True)) as reader:
                self.assertEqual(reader.execute('select count(*) from usage_v1').fetchone()[0],6)
                self.assertEqual(reader.execute('select count(*) from notes').fetchone()[0],6)
                self.assertEqual(reader.execute('pragma integrity_check').fetchone()[0],'ok')

    def test_isolated_disk_control(self):
        import study_release16 as audit
        from contextlib import closing
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from test_guard import m,gate,snapshot
        from scope3 import MODELS
        with TemporaryDirectory() as td,closing(sqlite3.connect(':memory:')) as db:
            m.init(db)
            gate.prepare(db)
            with db:
                db.execute('insert into config values(1,1,9999999999)')
                c=snapshot()
                a={r:dict(host=0,model=v,protocol='ordered-v2',host_row=0) for r,v in MODELS.items()}
                db.execute('insert into cycles values(0,?,?,?,?,?)',(m.stamp(),m.encode(c),m.encode(m.signals(c)),
                           m.encode(dict(row=0,correct=True)),m.encode(a)))
            gate.commit_current(db,0)
            for cold in (True,False):
                report=audit.disk_study(db,td,1,cold)
                self.assertEqual(report['windows'],1)
                self.assertEqual(len(report['series'][1]),1)
                self.assertEqual(list(Path(td).iterdir()),[])
