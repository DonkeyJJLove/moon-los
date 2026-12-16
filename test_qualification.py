"""Offline release checks. No system event log, network or real trial is used."""
import datetime as dt
import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

import alarm12
import evidence
import observe5
import scope3
from test_guard import gate, m, snapshot


class Projection(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        m.init(self.db)
        gate.prepare(self.db)
        self.start = 946684800
        with self.db:
            self.db.execute('insert into config values(1,?,?)',(self.start,self.start+259200))

    def append(self, i, commit=True, ms=None):
        c = snapshot()
        if i == 22:
            c[0].update(count=1,groups={'7/1':1})
        x = m.signals(c)
        answers = {k:dict(host=m.priority(x),lab=1,model=v) for k,v in scope3.MODELS.items()}
        if ms is not None:
            answers['Bielik']['ms'] = ms
        with self.db:
            self.db.execute('insert into cycles values(?,?,?,?,?,?)',
                            (i,m.stamp(self.start+60*i),m.encode(c),m.encode(x),
                             m.encode(dict(row=1,correct=True,name='control')),m.encode(answers)))
        if commit:
            gate.check(self.db,i,gate.identity(self.db,i))

    def test_same_prefix_and_view(self):
        for i in range(41):
            self.append(i)
        before = observe5.read(self.db,15,shadow=True)
        self.assertEqual(before[0][16],observe5.read(self.db,60,shadow=True)[26][16])
        self.assertEqual(before[0][16],alarm12.shadow_replay(self.db)[27])
        self.append(41)
        self.assertEqual(before[-1][16],alarm12.shadow_replay(self.db)[41])

    def test_readback_note_kind(self):
        self.append(0,False)
        self.db.execute("create trigger wrong after insert on notes begin update notes set kind='review'; end")
        with self.assertRaises(ValueError):
            gate.check(self.db,0,gate.identity(self.db,0))
        for table in ('bindings','notes','actions'):
            self.assertEqual(self.db.execute('select count(*) from '+table).fetchone()[0],0)

    def test_readback_binding(self):
        self.append(0,False)
        self.db.execute("create trigger wrong after insert on bindings begin update bindings set rev=2; end")
        with self.assertRaises(ValueError):
            gate.check(self.db,0,gate.identity(self.db,0))

    def test_readback_hold_with_other_digest(self):
        self.append(0,False)
        self.db.execute("create trigger wrong after insert on actions begin insert into notes values(0,'review','another'); end")
        with self.assertRaises(ValueError):
            gate.check(self.db,0,'stale')

    def test_missing_latency_is_not_zero(self):
        self.append(0)
        self.append(1,ms=120)
        out=scope3.view(self.db)
        self.assertIsNone(out['series'][0][5])
        self.assertIsNone(out['series'][1][5])
        self.assertEqual(out['models'][0][-2:],[120,1])
        self.assertEqual(out['models'][1][-2:],['—',0])


    def test_trial_switch_rolls_back_policy(self):
        from unittest.mock import patch
        checks=iter((True,False))
        with patch.object(scope3.os,'getlogin',return_value='operator'):
            with self.assertRaises(ValueError):
                scope3.deploy(self.db,1,1,current=lambda:next(checks))
        self.assertEqual(scope3.active(self.db),(1,31))

    def test_missing_deadline_does_not_restart_trial(self):
        from unittest.mock import patch
        import types
        fake=types.SimpleNamespace(locking=lambda *a:None,LK_NBLCK=1)
        with tempfile.TemporaryDirectory() as td,patch.object(m,'ROOT',Path(td)),patch.dict('sys.modules',msvcrt=fake):
            run=Path(td)/'runs'/'20000101T000000000000Z'
            run.mkdir(parents=True)
            (run.parent/'last.txt').write_text(run.name)
            stop=Path(td)/'STOP'
            stop.touch()
            db=sqlite3.connect(run/'data.sqlite')
            m.init(db)
            db.close()
            with patch('sys.argv',['monitor3.py','--resume']),patch.object(m,'cycle') as cycle:
                with self.assertRaisesRegex(ValueError,'deadline'):m.main()
                self.assertTrue(stop.is_file())
                cycle.assert_not_called()

class Availability(unittest.TestCase):
    def sample(self):
        line=json.dumps(dict(run='r',session='z',batch='b',name='A',count='4',pace=30,prior=30,
                             state='OK',utc=m.stamp(10),**{'from':m.stamp(5)}))
        receipt=json.dumps(dict(commit='b',rows=1,available=m.stamp(15),
                                 sha256=hashlib.sha256(line.encode()).hexdigest()))
        return line,receipt

    def replay(self,*lines):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder,'feeds-20000101.jsonl').write_text('\n'.join(lines)+'\n',encoding='utf8')
            rows=[[n,m.stamp(t),[]]+[None]*11 for n,t in enumerate((0,12,16))]
            observe5.enrich(rows,Path(folder),'r')
            return [r[14] for r in rows]

    def test_no_visibility_before_commit(self):
        line,receipt=self.sample()
        rows=self.replay(line,receipt)
        self.assertNotIn('A',rows[1])
        self.assertEqual(rows[2]['A'][0],4)
        self.assertTrue(rows[2]['A'][4])

    def test_uncommitted_and_corrupt(self):
        line,receipt=self.sample()
        for seq in ([line],[line+' ',receipt],[line,line,receipt],[line,'{',receipt]):
            with self.subTest(seq=seq):
                self.assertFalse(any(self.replay(*seq)))

    def test_unknown_availability_retrospective(self):
        line,_=self.sample()
        d=json.loads(line)
        del d['batch']
        seq=list(evidence.committed_rows([json.dumps(d)]))
        self.assertEqual(seq[0]['name'],'A')
        self.assertNotIn('available',seq[0])
        self.assertFalse(self.replay(json.dumps(d))[2]['A'][4])

    def test_receipt_must_be_after_reading(self):
        line,receipt=self.sample()
        data=json.loads(receipt)
        data['available']=m.stamp(9)
        self.assertFalse(any(self.replay(line,json.dumps(data))))

    def test_discard_orphan_then_accept_next_batch(self):
        line,receipt=self.sample()
        bad=json.dumps(dict(json.loads(line),batch='bad',name='bad'))
        errors=[0]
        self.assertEqual([x['name'] for x in evidence.committed_rows([bad,line,receipt],errors)],['A'])
        self.assertEqual(errors,[1])


class Package(unittest.TestCase):
    def test_refuse_incompatible_history(self):
        from check_package import rollback_allowed
        self.assertTrue(rollback_allowed(15,[0]))
        self.assertFalse(rollback_allowed(15,[0,1]))
        self.assertTrue(rollback_allowed(16,[0,1]))
        self.assertFalse(rollback_allowed(16,[1,2]))
        self.assertFalse(rollback_allowed(16,[True]))

    def test_cannot_certify_dirty_build(self):
        import check_package
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'dist'
            out.mkdir()
            (out/'build-manifest.json').write_text('{"schema":2,"dirty":true}')
            with self.assertRaises(ValueError):check_package.verify(Path(td),'a'*40)


class Hypotheses(unittest.TestCase):
    def test_self_not_in_prediction(self):
        def generate(last):
            e=evidence.Explorer()
            for i in range(50):
                e.step(i,i*60,[i%2,0,0,0])
            return e.step(50,3000,last)
        a=generate([0,0,0,0]);b=generate([1,None,0,0])
        self.assertEqual(a['alternative'],b['alternative'])
        self.assertIsNone(b['prediction']['match'])
        self.assertEqual(b['last_gap'],[None,50,None,None])

    def test_periodic_state_and_negative_control(self):
        rows=[(i,(i%2,0,0,0)) for i in range(60)]
        altered=[(i,(i%2,0,i%5,0)) for i in range(60)]
        self.assertEqual(evidence.challenger(rows)['prob'][0],evidence.challenger(altered)['prob'][0])
        self.assertLess(evidence.challenger(rows)['prob'][0],.1)
        self.assertGreater(evidence.challenger(rows[:-1])['prob'][0],.9)

    def test_session_and_scope_reset(self):
        points=[dict(number=i+1,time=m.stamp(i*60),session='s',monitor='v1' if i<49 else 'v2',
                     counts=[0]*4,decision='ALLOW',proposed='summary') for i in range(50)]
        sc=dict(evidence.forecast_audit(evidence.explore(points,{19,32})))
        self.assertEqual(sc[50]['support'],0)
        self.assertEqual(sc[49]['support'],46)
        self.assertEqual(sc[49]['paired']['n'],sc[49]['comparison']['n'])
        self.assertEqual(sc[49]['paired']['active'],0)

    def test_excluded_rows_break_lags(self):
        rows=[(2*i,(i%2,0,0,0)) for i in range(60)]
        alt=evidence.challenger(rows)
        self.assertEqual(alt['prob'],alt['base'])


class Claims(unittest.TestCase):
    def setUp(self):
        c=snapshot()
        c[-1]['gap']=True
        self.p=alarm12.hypothesis_packet('r',1,[],{1:c},'v')
        self.reply=dict(packet_id=self.p['packet_id'],change='test',alternative='load',
                        falsifier='next',check='compare',unknown='actor')

    def test_correct_id_wrong_count_rejected_for_both(self):
        eid=self.p['evidence'][0]['evidence_id']
        for model in ('Bielik','GPT-OSS'):
            reply=dict(self.reply,model_id=model,evidence_ids=[eid])
            self.assertEqual(alarm12.adjudicate_claims(reply,self.p,model)['status'],'references_only')
            for n in (False,3,0):
                reply['claims']=[dict(evidence_id=eid,complete=True,count=n)]
                result=alarm12.adjudicate_claims(reply,self.p,model)
                self.assertEqual(result['status'],'facts_matched' if type(n) is int and n==0 else 'invalid')
                self.assertFalse(result['prose_verified'] or result['may_close'])

    def test_cannot_invent_missing_zero_or_future(self):
        eid=self.p['evidence'][3]['evidence_id']
        reply=dict(self.reply,model_id='Bielik',evidence_ids=[eid],
                   claims=[dict(evidence_id=eid,complete=False,count=0)])
        self.assertEqual(alarm12.adjudicate_claims(reply,self.p,'Bielik')['status'],'invalid')
        with self.assertRaises(ValueError):
            alarm12.hypothesis_packet('r',1,[dict(windows=[2],sources=[0])],{1:snapshot()},'v')

class Attribution(unittest.TestCase):
    def setUp(self):
        import qualify_actor as q
        self.q=q
        self.cohort=[dict(run='A',group=str(i),operation=str(i),object='obj',
                          effect='done',at=100,deadline=140) for i in range(4)]
        self.receipts=[dict(run='A',operation=str(i),object='obj',effect='done',actor=actor,
                            verified=True,producer='w',available=105) for i,actor in enumerate(q.ACTORS)]
        self.labels=[dict(run='A',operation=str(i),judge='j',actor=actor) for i,actor in enumerate(q.ACTORS)]

    def freeze(self):
        return self.q.lock(self.cohort,self.receipts,self.q.digest(self.cohort),'w')

    def grade(self):
        b=self.freeze()
        return self.q.score(b,b['sha256'],self.labels,'j',True)

    def test_small_perfect_sample_inconclusive(self):
        out=self.grade()
        self.assertEqual(out['ai']['matrix'],[2,2,0,0,0,0])
        self.assertGreater(out['limits_95']['fpr_upper'],.03)
        self.assertFalse(out['release_authorization'])

    def test_missing_late_and_ambiguous(self):
        self.receipts[0].update(verified=False)
        self.receipts[1].update(effect='other')
        self.receipts[2].update(available=141)
        self.receipts.append(self.receipts[3])
        out=self.grade()
        self.assertEqual(out['ai']['matrix'],[0,0,0,0,2,2])
        self.assertEqual(out['ai']['coverage'],0)
        self.assertIsNone(out['ai']['fpr'])
        self.assertEqual(out['ai']['missed'],1)
        self.assertEqual(out['ai']['worst_false'],1)

    def test_no_truth_in_input_or_changed_predictions(self):
        b=self.freeze()
        b['decisions'][0]['answer']='agent'
        with self.assertRaises(ValueError):self.q.score(b,b['sha256'],self.labels,'j')
        self.cohort[0]['label']='agent'
        with self.assertRaises(ValueError):self.freeze()

    def test_split_run_or_duplicate(self):
        self.receipts[0]['run']='B'
        with self.assertRaises(ValueError):self.freeze()
        self.receipts[0]['run']='A'
        self.labels.append(self.labels[0])
        with self.assertRaises(ValueError):self.grade()

    def test_same_producer_cannot_grade(self):
        b=self.freeze()
        with self.assertRaises(ValueError):self.q.score(b,b['sha256'],self.labels,'w')

    def test_missing_label_or_cluster_blocks_bounds(self):
        self.cohort[1]['group']='0'
        self.assertIsNone(self.grade()['limits_95'])
        self.cohort[1]['group']='1'
        self.labels.pop()
        self.assertEqual(self.grade()['unlabelled'],1)
        self.assertIsNone(self.grade()['limits_95'])

    def test_numerical_limits(self):
        self.assertAlmostEqual(self.q.upper(1,2,.05),.95**.5)
        self.assertLess(self.q.upper(0,99,.05),.03)
        self.assertGreater(self.q.upper(0,98,.05),.03)
        self.assertIsNone(self.q.upper(0,0,.05))
