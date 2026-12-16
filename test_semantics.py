"""Independent counterexamples for semantic replay. No external actions or endpoints."""
import sqlite3
import unittest
from unittest.mock import patch
from audit_validation import digest
import alarm12
import semantics as s
import participation as a
import study_consumption as pairs
from qualify_actor import score
from scope3 import MODELS
from test_guard import m, gate, snapshot


class Association(unittest.TestCase):
    def setUp(self):
        self.target=(0,'1/4')
        self.related=(0,'2/4')
        self.other=(2,'3/4')
        self.hist=[(i,(2,0,1,0),frozenset([self.target,self.related,self.other]) if i%4==0 else frozenset())
                   for i in range(60)]
        self.plan=s.hypotheses(self.hist)[0]

    def predict(self,facts,quality=(True,)*4):
        return s.masked(self.plan,frozenset(facts),quality,frozenset())[0]

    def test_mask_makes_answers_invisible(self):
        self.assertEqual(self.predict([self.related]),self.predict([self.target,self.related]))
        self.assertFalse(self.predict([self.target])['any'])

    def test_same_sensor_and_independent_channel(self):
        visible=self.predict([self.related,self.other])
        self.assertTrue(visible['cross'] and visible['same'])
        self.assertFalse(self.predict([self.related])['cross'])
        self.assertFalse(self.predict([self.other])['same'])

    def test_source_gap_never_overwrites_known_state(self):
        self.assertTrue(self.predict([self.other],(True,False,True,True))['any'])
        self.assertFalse(self.predict([self.other],(True,True,False,True))['any'])
        self.assertFalse(self.predict([self.other],(False,True,True,True))['available'])

    def test_not_accepted_without_later_repetition(self):
        self.hist[40:]=[(j,(0,0,0,0),()) for j in range(40,60)]
        self.assertFalse(s.hypotheses(self.hist)[0][0][1])

    def test_do_not_convert_bad_input_to_zero(self):
        current=snapshot()
        self.assertEqual(s.groups(current)[0],(0,0,0,0))
        current[2]['gap']=True
        self.assertIsNone(s.groups(current)[0][2])
        current[0].update(groups={'1/3':True},count=1)
        with self.assertRaises(ValueError):s.groups(current)

    def test_second_target_screen(self):
        plan=s.fit_groups(self.hist)
        before=s.reconstruct(plan,{self.related,self.other})
        after=s.reconstruct(plan,{self.target,self.related,self.other})
        self.assertEqual(before[self.target],after[self.target])
        self.assertGreater(before[self.target],.5)
        self.assertEqual(s.contrast(plan,{self.related,self.other},True)['errors'],1)
        self.assertEqual(s.contrast(plan,set(),False),dict(status='partial'))

    def test_s2_cold_start_and_performance_cap(self):
        self.assertIsNone(s.fit_groups(self.hist[:19]))
        many=[(i,(),{(1,str(k)+'/0') for k in range(25)}) for i in range(20)]
        self.assertIsNone(s.fit_groups(many))

    def test_s2_reference_for_every_mask(self):
        import study_ablation
        hist=[(j,(),{(i%4,str(i)+'/4') for i in range(9) if (j+i*i)%7 in (1,2)}) for j in range(57)]
        plans=study_ablation.models([g for _,_,g in hist])
        ranking=s.fit_groups(hist)
        for mask in range(512):
            seen={k for i,k in enumerate(sorted(plans)) if (1<<i)&mask}
            fast=s.reconstruct(ranking,seen)
            for k,model in plans.items():
                self.assertEqual(fast[k],study_ablation.predict(model,seen-{k})['G'])

    def test_limit_has_explicit_status(self):
        h=[(j,(129,0,0,0),{(0,str(i)+'/4') for i in range(129)}) for j in range(23)]
        self.assertEqual(s.hypotheses(h),([],'limit'))

    def test_interaction_not_constancy(self):
        h=[(j,(j%2,0,0,0),()) for j in range(60)]
        r=s.forecast(h)
        self.assertLess(r[0]['p'],.1)
        self.assertTrue(r[0]['terms'])
        self.assertFalse(r[1]['terms'])
        self.assertGreater(s.forecast(h[1:]+[(60,(0,0,0,0),())])[0]['p'],.9)

    def test_dropped_rows_are_not_nominal_lags(self):
        h=[(j*2,(j%2,0,0,0),()) for j in range(60)]
        self.assertFalse(s.forecast(h)[0]['terms'])


class Usage(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        m.init(self.db)
        gate.prepare(self.db)
        self.db.execute('insert into config values(1,1,9999999999)')
        self.db.commit()
        self.observer=dict(session='a'*32,build='DEV')

    def cycle(self,i,usage=True,missing=False):
        if usage and 'usage' not in self.observer:m.usage_mode(self.db,self.observer,True)
        def model(port,payload):
            role=next(k for k in m.MODELS if m.MODELS[k]==port)
            if missing and role=='Bielik':return dict(host=None,lab=None)
            return dict(host=0,lab=0,model=MODELS[role],protocol='ordered-v2',host_row=0)
        with (patch.object(m,'collect',side_effect=lambda x:snapshot()),
              patch.object(m,'classify',side_effect=model),
              patch.object(m,'stamp',return_value=m.stamp(900000000+60*i))):
            m.cycle(self.db,self.observer)
        gate.check(self.db,i,gate.identity(self.db,i),record_use=usage)

    def trace(self,i=0):
        return alarm12.shadow_replay(self.db)[i+1]['trace']

    def test_readback_and_alternating_roles(self):
        self.cycle(0)
        self.cycle(1)
        p,q=self.trace(),self.trace(1)
        self.assertEqual(p['roles'],q['roles'][::-1])
        self.assertEqual(p['usage'],'consistent')
        self.assertTrue(q['linked'])
        self.assertIsNone(q['external'])
        self.assertIn('nieustalony',s.display_trace(q))
        calls=self.db.execute('select proposed_call,checked_call from usage_v1').fetchall()
        self.assertEqual(len(set(sum(calls,()))),4)

    def test_hold_even_with_a_call(self):
        self.cycle(0,missing=True)
        self.assertEqual(self.trace()['usage'],'consistent')
        self.assertEqual(self.trace()['state'],'hold')
        self.assertFalse(self.trace()['linked'])

    def test_no_backfill(self):
        self.cycle(0,False)
        m.usage_mode(self.db,self.observer,False)
        self.assertNotIn('usage',self.observer)
        self.assertEqual(self.trace()['usage'],'legacy')
        with self.assertRaises(ValueError):m.usage_mode(self.db,self.observer,True)

    def test_deliberate_omission(self):
        self.cycle(0)
        self.db.execute('delete from usage_v1')
        self.assertEqual(self.trace()['usage'],'absent')
        self.assertFalse(self.trace()['linked'])

    def test_corrupted_usage(self):
        self.cycle(0)
        self.db.execute('update usage_v1 set checked_call=proposed_call')
        self.assertEqual(self.trace()['state'],'conflict')

    def test_tamper_after_save_rolls_back_whole_gate(self):
        m.usage_mode(self.db,self.observer,True)
        self.db.execute("""create trigger poison after insert on usage_v1
                         begin update notes set kind='review'; end""")
        with self.assertRaisesRegex(ValueError,'usage readback'):
            self.cycle(0)
        for table in ('usage_v1','actions','bindings','notes'):
            self.assertEqual(self.db.execute('select count(*) from '+table).fetchone()[0],0)
        self.assertEqual(self.db.execute('select count(*) from cycles').fetchone()[0],1)

    def test_clock_rollback(self):
        with patch.object(m.time,'time_ns',side_effect=[9,9,9,9,8]):
            self.cycle(0)
        self.assertEqual(self.trace()['usage'],'clock')
        self.assertFalse(self.trace()['linked'])

    def test_receipt_time_is_bound(self):
        with patch.object(m.time,'time_ns',return_value=9):
            self.cycle(0)
        self.assertTrue(self.trace()['linked'])
        self.db.execute('update usage_v1 set at_ns=8')
        self.assertEqual(self.trace()['usage'],'conflict')

    def test_same_trace_when_truncated(self):
        for i in range(32):self.cycle(i)
        final=alarm12.shadow_replay(self.db)
        for i in (0,15,19,21,30):
            self.assertEqual(alarm12.shadow_replay(self.db,through=i)[i+1],final[i+1])
        self.assertEqual(len(final[32]['semantic']['h4']),4)
        self.assertTrue(final[32]['semantic']['known'])

    def test_switch_generation_invalidates_only_new_context(self):
        for i in range(22):self.cycle(i)
        self.db.execute("insert into policies(rev,mask) values(2,31)")
        self.db.commit()
        self.cycle(22)
        p=alarm12.shadow_replay(self.db)
        self.assertEqual(p[22]['semantic']['size'],21)
        self.assertEqual(p[23]['semantic']['size'],0)

    def test_invalid_prior_roles_and_proofs(self):
        for i in range(4):self.cycle(i)
        self.db.execute("update actions set checked_by=agent where i=0")
        self.db.execute("update notes set digest='x' where i=1")
        self.db.execute("update actions set proposed='review' where i=2")
        self.db.execute("update policies set mask=0")
        self.assertTrue(all(not self.trace(i)['linked'] for i in range(4)))

    def test_equal_counts_different_effect(self):
        self.cycle(0)
        self.db.execute("insert into policies(rev,mask) values(2,0)")
        self.db.commit()
        self.cycle(1)
        p,q=self.trace(),self.trace(1)
        self.assertEqual(p['activity'],q['activity'])
        self.assertEqual((p['state'],q['state']),('linked','hold'))


class Participation(unittest.TestCase):
    def setUp(self):
        db=sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        pairs.setup(db)
        self.db=db
        self.c,self.events=pairs.operation(0,['p1'],db,'summary')

    def lock(self,events,reg=pairs.REGISTRY):
        return a.lock([self.c],events,reg,digest([[self.c],reg]))

    def result(self,events,reg=pairs.REGISTRY):
        return self.lock(events,reg)['decisions'][0]['answer']

    def test_unused_ai_output(self):
        self.assertEqual(self.result(self.events),'script')
        self.assertEqual(self.lock(self.events),self.lock(list(reversed(self.events))))

    def test_agent_and_person_and_mixed(self):
        alt=dict(pairs.REGISTRY,p1='person')
        self.assertEqual(self.result(self.events,alt),'person')
        self.c,events=pairs.operation(1,['p0','p1'],self.db,'summary')
        self.assertEqual(self.result(events,alt),'mixed')
        self.c,events=pairs.operation(2,['p0'],self.db,'summary')
        self.assertEqual(self.result(events),'agent')

    def test_missing_and_late_agree_at_cutoff(self):
        before=self.lock(self.events[:-1])
        self.events[-1]['available']+=100
        self.assertEqual(before,self.lock(self.events))
        self.assertIsNone(self.result(self.events))

    def test_equivalent_payload_wrong_producer(self):
        self.events[2]['uses'][0][0]=self.events[0]['call']
        self.assertIsNone(self.result(self.events))

    def test_readback_alone_insufficient(self):
        self.assertIsNone(self.result(self.events[:2]+self.events[3:]))
        self.assertIsNone(self.result(self.events[1:2]+self.events[2:-1]))

    def test_duplicate_or_untrusted(self):
        self.assertIsNone(self.result(self.events+self.events[1:2]))
        self.events[1]['verified']=False
        self.assertIsNone(self.result(self.events))

    def test_no_unknown_features(self):
        with self.assertRaises(ValueError):self.lock([dict(self.events[0],actor='agent')])
        with self.assertRaises(ValueError):self.lock([dict(self.events[0],verified=1)])

    def test_other_trial_and_revision(self):
        self.assertIsNone(self.result([dict(self.events[0],generation=6)]+self.events[1:]))
        with self.assertRaises(ValueError):self.lock([dict(self.events[0],run='wrong')])

    def test_external_judge_required(self):
        b=self.lock(self.events)
        with self.assertRaises(ValueError):score(b,b['sha256'],[],'sink')
        self.assertIsNone(score(b,b['sha256'],[],'other')['limits_95'])

    def test_temporal_order(self):
        self.events[1]['at']=103
        self.events[1]['available']=104
        self.assertIsNone(self.result(self.events))

    def test_repeated_operation_id_in_other_trial(self):
        c=dict(self.c,run='other')
        events=[dict(x,run='other') for x in self.events]
        events[-1]['record']=a.write_id(events[2])
        scope=digest([[self.c,c],pairs.REGISTRY])
        result=a.lock([self.c,c],self.events+events,pairs.REGISTRY,scope)
        self.assertEqual([x['answer'] for x in result['decisions']],['script','script'])

    def test_different_label_names_alone_do_not_change_evidence(self):
        with self.assertRaises(ValueError):self.lock([dict(self.events[0],source='other',verified='verified')])
