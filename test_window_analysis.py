import json, sqlite3, unittest, tempfile
from pathlib import Path
from unittest.mock import patch
import alarm12 as alerts, monitor3 as m, gate3, scope3, health10, advice3
from test_guard import snapshot
import window_analysis as wa

RUN='20000101T000000000000Z'


def fixture(kind='pair', size=21, target=126):
    db=sqlite3.connect(':memory:')
    m.init(db)
    gate3.prepare(db)
    db.execute('insert into config values(1,?,?)',(946684800,946684800+259200))
    for i in range(size):
        c=snapshot()
        counts=(1,1) if kind=='new' else ((1,0) if i%2==0 else (0,30))
        if i==size-1:
            counts=(1,1) if kind=='new' else (1,target)
        for j,n in zip([0,3],counts):
            key=str(10+j+100*int(kind in ('new','merged') and i==size-1))+'/4'
            c[j].update(count=n,groups={key:n} if n else {})
        h=m.signals(c)
        answers={name:dict(host=m.priority(h),lab=1,ms=15,model=ident) for name,ident in scope3.MODELS.items()}
        db.execute('insert into cycles values(?,?,?,?,?,?)',(i,m.stamp(946684800+i*60),m.encode(c),m.encode(h),m.encode(dict(row=1,name="laboratorium",correct=True)),m.encode(answers)))
        db.commit()
        gate3.commit_current(db,i)
    return db


def change(db,i,j,**kw):
    c=json.loads(db.execute('select channels from cycles where i=?',(i,)).fetchone()[0])
    c[j].update(kw)
    db.execute('update cycles set channels=? where i=?',(m.encode(c),i))
    db.commit()


def view(db,index=20,run=RUN):
    return wa.explain_window(db,run,index)


class Window(unittest.TestCase):
    def make(self,*a,**k):
        db=fixture(*a,**k)
        self.addCleanup(db.close)
        return db

    def test_F01_novel(self):
        db=self.make('new')
        core=view(db)['core']
        self.assertEqual([x['bases'] for x in core['signals']],[['novel']])
        self.assertEqual(core['results']['host'],0)
        change(db,20,0,groups={'10/4':1})
        self.assertNotIn('novel',view(db)['core']['results']['fired'])

    def test_F02_burst_and_independent_gap(self):
        for n in [126,120,119,0]:
            db=self.make(target=n)
            c=view(db)['core']
            self.assertEqual(c['history']['burst3']['threshold'],120)
            self.assertEqual('burst3' in c['results']['fired'],n>=120)
            self.assertEqual('relation' in c['results']['fired'],n>0)
            change(db,20,1,ok=False,gap=True)
            after=view(db)['core']
            self.assertEqual('burst3' in after['results']['fired'],n>=120)
            self.assertEqual('relation' in after['results']['fired'],n>0)
            change(db,20,3,ok=False,gap=True)
            self.assertIsNone(view(db)['core']['sources'][3]['total'])

    def test_F03_later(self):
        db=self.make(size=24)
        change(db,20,3,ok=False,gap=True,category='denied')
        result=view(db)
        self.assertIsNone(result['core']['sources'][3]['observed'])
        self.assertEqual(result['extensions'][0]['payload']['recovery']['Security'][2],24)
        db.execute('delete from cycles where i>20')
        self.assertEqual(result['core_sha256'],view(db)['core_sha256'])

    def test_F05_all_groups(self):
        db=self.make('new')
        change(db,20,3,groups={str(i)+'/4':1 for i in range(14)},count=14)
        self.assertEqual(len(view(db)['core']['sources'][3]['groups']),14)

    def test_F06_limits(self):
        db=self.make()
        self.assertFalse(view(db,19)['core']['results']['fired'])
        self.assertEqual(view(db)['core']['history']['pair03']['accepted'],list(range(1,21)))
        self.assertEqual(view(db,19)['core']['history']['pair03']['n'],19)

    def test_F08_case_scope(self):
        db=self.make()
        a=view(db)['core']
        b=view(db,run='20000102T000000000000Z')['core']
        self.assertEqual(len({s['case_id'] for s in a['signals']+b['signals']}),4)
        self.assertEqual(len({s['id'] for s in a['signals']}),2)

    def test_F11_round_trip(self):
        d=view(self.make())
        self.assertEqual(wa.load_record(wa.canonical(d)),d)
        with self.assertRaises(ValueError):wa.decode('{"i":1,"i":2}')
        d['core']['signals'][0]['case_id']='f'*64
        with self.assertRaises(ValueError):wa.load_record(wa.canonical(d))

    def test_F15_pending(self):
        db=self.make()
        db.execute('update cycles set answer=null where i=20')
        self.assertEqual(view(db)['core']['results']['status'],'pending')

    def test_F16_no_external_effect(self):
        db=self.make()
        self.assertEqual(view(db)['core']['operation']['trace']['state'],'linked')
        db.execute("update actions set decision='HOLD' where i=20")
        d=view(db)['core']
        self.assertEqual(d['operation']['trace']['state'],'conflict')
        self.assertIsNone(d['operation']['trace']['external'])

    def test_feed_scope_and_due(self):
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/'feeds-20000101.jsonl'
            file.touch()
            data=[dict(run=x,utc=m.stamp(),name='S',pace=30,prior=30,state='OK') for x in [RUN,'other',None]]
            with patch('evidence.committed_rows',return_value=data):
                self.assertEqual(health10.feeds(Path(tmp),RUN)[0][0][1],1)
        self.assertEqual(health10.due_counts(['full']*8+['denied','missed','disabled','paused']),(8,10,9))
        self.assertIsNone(health10.due_counts(None))

    def test_advice_is_not_effect(self):
        for key,code in [('access','valid'),('unknown','unknown'),('queue','mismatch')]:
            self.assertEqual(advice3.validate(dict(action=key,option=1,verify=key),'access')['code'],code)
        self.assertIsNone(view(self.make())['core']['operation']['effect'])

    def test_F04_mask_one_origin(self):
        db=self.make()
        d=view(db)
        changed=wa.simulate(db,d,21,3)
        self.assertEqual(changed['changed']['rule/pair03'],['T','U'])
        self.assertEqual(changed['changed']['rule/burst3'],['T','U'])
        self.assertIn('rule/burst0',changed['same'])
        other=wa.simulate(db,d,21,1)
        self.assertTrue({'rule/pair03','rule/burst3'}<=set(other['same']))
        self.assertEqual(d['core_sha256'],view(db)['core_sha256'])

    def test_F07_engine_does_not_change_action(self):
        db=self.make()
        d=view(db)
        key=d['core_sha256']
        with self.assertRaises(ValueError):wa.attach_engine(d,[],lambda x:dict(token='stale'))
        wa.attach_engine(d,[],lambda x:dict(token=x['token'],rules=[]))
        self.assertIsNone(d['core']['versions']['project_at_event'])
        self.assertEqual(view(db)['core_sha256'],key)
        self.assertEqual(d['core_sha256'],key)

    def test_F11_changed_graph_even_with_new_digest(self):
        for kind in ('edge','future','basis'):
            d=view(self.make())
            c=d['core']
            if kind=='edge':c['graph']['edges'].append(['rule/gap','src/0','link'])
            if kind=='future':c['history']['pair03']['accepted'].append(21)
            if kind=='basis':c['signals'][0]['bases']=['gap']
            d['core_sha256']=wa.digest(c)
            with self.assertRaises(ValueError):wa.load_record(wa.canonical(d))

    def test_F13_hidden_causes(self):
        cases=[]
        for label in ('maintenance','accounting'):
            db=self.make()
            db.execute('create table independent_labels(label)')
            db.execute('insert into independent_labels values(?)',(label,))
            c=view(db)['core']
            self.assertIsNone(c['cause']['actor'])
            cases.append(wa.canonical(c))
        self.assertEqual(*cases)

    def test_F10_closed_snapshot_and_selection(self):
        db=self.make()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            d=root/'runs'/RUN
            d.mkdir(parents=True)
            file=d/'data.sqlite'
            out=sqlite3.connect(file)
            db.backup(out)
            out.close()
            pointer=d.parent/'last.txt'
            pointer.write_text(RUN)
            before=file.read_bytes()
            r=dict(run=RUN,i=20,utc=view(db)['core']['utc'],depth=2)
            fn=lambda x:dict(token=x['token'],rules=[])
            result=wa.serve(r,fn,root)
            self.assertEqual(wa.load_record(result['record'])['core_sha256'],result['hash'])
            self.assertFalse(json.loads(result['redacted'])['reproducible'])
            self.assertNotIn(RUN,result['redacted'])
            for change in (dict(utc=r['utc']+'1'),dict(case='wrong'),dict(hash='wrong'),dict(basis='wrong')):
                with self.assertRaises(ValueError):wa.serve(dict(r,**change),fn,root)
            def rotate(x):
                pointer.write_text('20000102T000000000000Z')
                return fn(x)
            with self.assertRaises((ValueError,OSError)):wa.serve(r,rotate,root)
            self.assertEqual(before,file.read_bytes())

    def test_F03_timing(self):
        for step,expected in [(90,True),(91,False),(0,False),(-1,False)]:
            db=self.make(size=24)
            change(db,20,3,ok=False,gap=True,category='denied')
            for n in range(1,4):
                change(db,20+n,3,ok=True,gap=False,count=0,groups={})
                db.execute('update cycles set utc=? where i=?',(m.stamp(946686000+step*n),20+n))
            r=view(db)['extensions'][0]['payload']['recovery']
            self.assertEqual(r['Security'][2] is not None,expected)
            if not expected:self.assertNotIn('powrót w oknie #',wa.present(view(db),db)['later'])
        db=self.make(size=24)
        change(db,20,3,ok=False,gap=True,category='denied')
        db.execute('delete from cycles where i=21')
        self.assertIsNone(view(db)['extensions'][0]['payload']['recovery']['Security'][2])

    def test_merged_bases(self):
        db=self.make('merged',target=1)
        self.assertEqual([x['bases'] for x in view(db)['core']['signals']],[['novel','pair03']])
