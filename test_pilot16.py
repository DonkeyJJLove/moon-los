"""Receipt integrity checks on a private disk, without live models or OS logs."""
from contextlib import closing,contextmanager
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import gate3 as gate
import monitor3 as m
import scope3
from test_guard import snapshot


@contextmanager
def control(vote=0):
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'data.sqlite'
        with closing(sqlite3.connect(path)) as db:
            m.init(db)
            gate.prepare(db)
            obs=dict(session='a'*32)
            with db:
                db.execute('insert into config values(1,1,9999999999)')
                m.configure_usage(db,obs,True,{'MOON_USAGE_RESEARCH':'1'})
            def answer(port,payload):
                name=next(k for k in m.MODELS if port==m.MODELS[k])
                return dict(model=scope3.MODELS[name],protocol='ordered-v2',host_row=0,host=vote,lab=0)
            with patch.object(m,'collect',lambda _:snapshot()),patch.object(m,'classify',answer),gate.receipt_reader(path) as read:
                m.cycle(db,obs)
                yield db,read


class Pilot(unittest.TestCase):
    def test_vote_is_not_boolean(self):
        for v in (True,False,1.0,0.0,4):
            with self.subTest(v=v),control(v) as (db,read):
                key=gate.commit_current(db,0)
                self.assertEqual(db.execute('select decision,proposed from actions').fetchone(),('HOLD','none'))
                self.assertEqual(read(0,key),'hold')

    def test_pair_and_reopen(self):
        for v in (0,False,None):
            with self.subTest(v=v),control(v) as (db,read):
                with patch.object(json,'loads',wraps=json.loads) as decodes:
                    state=read.commit(db,0)
                    self.assertEqual(decodes.call_count,3)
                self.assertEqual(state,'linked' if type(v) is int else 'hold')
                self.assertEqual(state,read(0,gate.identity(db,0)))
                self.assertIsNone(read.commit(db,0))
                self.assertEqual(db.execute('select count(*) from usage_v1').fetchone()[0],1)

    def test_tamper_after_commit(self):
        changes=[
            "update cycles set host='{}'", "update cycles set answer='{}'",
            "update cycles set channels='[]'", "update cycles set utc='later'",
            "update notes set kind='review'", "update notes set digest='wrong'",
            'delete from notes', "update actions set proposed='review'",
            "update actions set agent='other'", "update actions set checked_by='other'",
            "update actions set cycle_hash='other'", "update actions set why='later'",
            "update actions set decision='HOLD'", "update policies set mask=0",
            'update bindings set rev=2', 'update config set start=2',
            "update usage_v1 set proof='other'", 'update usage_v1 set at_ns=1',
            "update usage_v1 set proposed_call='other'", "update usage_v1 set checked_call='other'",
            'delete from usage_v1','delete from actions','delete from cycles','delete from bindings']
        original=gate.check
        for sql in changes:
            with self.subTest(sql=sql),control() as (db,read):
                def delayed(*args,**kw):
                    key=original(*args,**kw)
                    self.assertFalse(db.in_transaction)
                    with db:db.execute(sql)
                    return key
                with patch.object(gate,'check',delayed):
                    self.assertRaises(ValueError,read.commit,db,0)

    def test_clock_not_confirmed(self):
        with control() as (db,read):
            with patch.object(gate.time,'time_ns',lambda:1):
                self.assertRaises(ValueError,read.commit,db,0)

    def test_control_plan(self):
        import study_office as office
        self.assertEqual(office.PLAN_ID,'5d4568790cc044eda730627a265b3480351cfa62638eea29bfcf08a911cea98d')
        for i,v in enumerate(office.PLAN):
            self.assertEqual(m.priority(m.signals(office.batch(i))),v)
            self.assertEqual(m.fixture(i)[1],office.CONTROL[i])


class Recurrence(unittest.TestCase):
    def test_refuse_future_or_mixed_order(self):
        from study_recurrence import renewal,ZERO
        for seq in ([0,1,3],[2,1,2],[0,2,2],[]):
            self.assertRaises(ValueError,renewal,[(i,ZERO,()) for i in seq],2)

    def test_adjacency_before_learning(self):
        from study_recurrence import renewal,ZERO
        y=(1,0,0,0)
        self.assertEqual(renewal([(i,y,()) for i in range(8)],7),y)
        self.assertEqual(renewal([(i*2,y,()) for i in range(8)],14),ZERO)
