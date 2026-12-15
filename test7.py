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
