import tempfile
from pathlib import Path
import sqlite3
import time
import unittest
from unittest.mock import patch
import json
import pilot_document as kit
from test_guard import m,snapshot,gate

def rows(*ids,cursor=41):
    return dict(ok=True,gap=False,more=False,to=cursor,count=len(ids),
                groups={f'{i}/4':ids.count(i) for i in ids})


class Worksheet(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        self.entries=[(42,6101,4),(43,6102,4),(44,6103,4)]
        self.windows=[(5,rows()),(6,rows(6101,cursor=42)),(7,rows(6102,6103,cursor=44))]
        self.ref='b'*32

    def test_split(self):
        self.assertEqual(kit.reconcile(self.windows,self.entries)[0],{6101:7,6102:8,6103:8})

    def test_gap_and_unavailable(self):
        for k,v in [('ok',False),('more',True),('gap',True),('count',True),('to',40)]:
            windows=list(self.windows)
            windows[1]=(6,dict(windows[1][1],**{k:v}))
            self.assertFalse(kit.reconcile(windows,self.entries)[0])

    def test_ambiguous(self):
        for ids in [(),(6101,6101),(6102,)]:
            w=[self.windows[0],(6,rows(*ids,cursor=42))]
            self.assertFalse(kit.reconcile(w,self.entries)[0])

    def test_conflict(self):
        for events in [self.entries*2,self.entries[::-1],[(42,6102,4)],[(42,6101,2)],[(41,6101,4)]]:
            self.assertRaises(ValueError,kit.reconcile,self.windows,events)

    def test_end_of_read(self):
        self.assertEqual(kit.reconcile(self.windows[:2],self.entries)[0],{6101:7})
        self.assertEqual(kit.reconcile(self.windows,self.entries[:1])[0],{6101:7})

    def test_correctness_is_separate(self):
        events=[]
        self.assertFalse(kit.sheet(self.root,self.ref,lambda _:'51',lambda *x:events.append(x)))
        self.assertEqual(events,[(event,self.ref) for event in kit.EVENTS])
        self.assertRaises(FileExistsError,kit.sheet,self.root,self.ref,lambda _:'50',self.fail)

    def test_partial(self):
        events=[]
        self.assertRaises(ValueError,kit.sheet,self.root,self.ref,lambda _:'bad',lambda i,_:events.append(i))
        self.assertEqual(events,[6101])
        self.assertFalse((self.root/'rozliczenie.csv').exists())

    def test_only_the_pinned_observer_can_continue_after_ui_upgrade(self):
        run='20000101T000000000000Z'
        meta=dict(source_commit='a'*40,engine={'monitor3.py':'B'*64})
        old=dict(commit='c'*40,manifest='d'*64,monitor_sha256='B'*64,session='e'*32,build='16.0.1.0')
        pin='F'*64
        with patch.object(kit,'PIN',pin):
            self.assertRaises(ValueError,kit.observer_id,meta,run,old)
            binding=kit.observer_binding(pin,run,old)
            with patch.object(kit,'CONTINUING_OBSERVER',binding):
                self.assertEqual(kit.observer_id(meta,run,old),(binding,old['session']))
                for field in old:
                    self.assertRaises(ValueError,kit.observer_id,meta,run,dict(old,**{field:'other'}))
                self.assertRaises(ValueError,kit.observer_id,meta,'other',old)
                self.assertRaises(ValueError,kit.observer_id,dict(meta,engine={'monitor3.py':'C'*64}),run,old)
                with patch.object(kit,'PIN','1'*64):
                    self.assertRaises(ValueError,kit.observer_id,meta,run,old)

    def test_freshness_pinning_trial(self):
        base=self.root/'dist'
        p=base/'runs'/'20261216T000000000000Z'
        p.mkdir(parents=True)
        (p.parent/'last.txt').write_text(p.name)
        exe=base/'MOON-LOS.exe'
        exe.write_bytes(b'fixture')
        spec=base/'build-manifest.json'
        spec.write_text(json.dumps(dict(source_commit='a'*40,exe_sha256=kit.file_hash(exe),ui_version='16.0.6.0',dirty=False)))
        pin=kit.file_hash(spec)
        live=p/'report.json'
        live.write_text(json.dumps(dict(status='running',updated=m.stamp())))
        db=sqlite3.connect(p/'data.sqlite')
        self.addCleanup(db.close)
        m.init(db)
        gate.prepare(db)
        sample=snapshot()
        sample[0]['observer']=dict(commit='a'*40,manifest=pin.lower())
        with db:
            db.execute('insert into config values(1,1,?)',(time.time()+300,))
            db.execute('insert into cycles values(0,?,?,?,?,?)',(m.stamp(),m.encode(sample),'{}','{}','{}'))
            db.execute("insert into actions values(0,'','HOLD','','','','')")
        with patch.object(kit,'PIN',pin):
            anchor,_=kit.snapshot(base)
            with db:db.execute('update config set deadline=NULL where id=1')
            self.assertEqual(kit.snapshot(base)[0],anchor)
            live.write_text(json.dumps(dict(status='running',updated=m.stamp(time.time()-300))))
            self.assertRaises(ValueError,kit.snapshot,base)
            (base/'STOP').touch()
            self.assertEqual(kit.snapshot(base,anchor)[0],anchor)
            self.assertRaises(ValueError,kit.snapshot,base,dict(anchor,start=2))
            exe.write_bytes(b'changed')
            self.assertRaises(ValueError,kit.snapshot,base,anchor)
