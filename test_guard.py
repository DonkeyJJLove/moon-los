import monitor3 as m,gate3 as gate,advice3 as advisor,sqlite3,unittest,json,tempfile
from pathlib import Path
from unittest.mock import patch
def snapshot():
    data=[dict(ok=True,more=False,gap=False,count=0,groups={},to=10) for n in range(4)]
    data[0].update(profiles=dict(Domain=True,Private=True,Public=True),protection=dict.fromkeys(advisor.HEALTH,True))
    return data
def mock(port,x):return advisor.validate(dict(action=x['kind'],option=1,verify=x['kind']),x['kind'])
class Guard(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:');m.init(self.db);gate.prepare(self.db)
    def tearDown(self):self.db.close()
    def apply(self,data,v1,v2,stale=False):
        a,b=m.MODELS
        self.db.execute('insert into cycles values(1,?,?,?,?,?)',(m.stamp(),m.encode(data),m.encode(m.signals(data)),'{}',m.encode({a:dict(host=v1,model="bielik-research-q8"),b:dict(host=v2,model="gpt-oss-20b-MXFP4.gguf")})))
        self.db.commit()
        key=gate.identity(self.db,1)
        for t in range(2):gate.check(self.db,1,'bad' if stale else key)
        self.assertEqual(self.db.execute('select count(*) from actions').fetchone()[0],1)
        return self.db.execute('select kind from notes').fetchall()
    def test_normal(self):self.assertEqual(self.apply(snapshot(),0,0),[('summary',)])
    def test_denial(self):
        c=snapshot();c[3].update(ok=False,gap=True,category='denied')
        self.assertEqual(self.apply(c,-1,-1),[('review',)])
    def test_disagree(self):self.assertFalse(self.apply(snapshot(),0,1))
    def test_lost(self):self.assertFalse(self.apply(snapshot(),None,0))
    def test_unbound(self):self.assertFalse(self.apply(snapshot(),0,0,True))
    def test_defender(self):
        c=snapshot();c[2]['groups']={'1116/3':1}
        self.assertFalse(self.apply(c,0,0))
    def test_protection(self):
        c=snapshot();c[0]['protection']['Realtime']=False
        self.assertFalse(self.apply(c,0,0))
    def test_profiles(self):
        c=snapshot();c[0]['profiles']={}
        self.assertFalse(self.apply(c,0,0))
    def test_recovery(self):
        c=snapshot();c[3].update(ok=False,gap=True,category='denied')
        state=advisor.build(c,{},mock,sample=(0,0))
        self.assertEqual(state['issues'][0]['kind'],'access')
        for n in (1,2,3):
            state=advisor.build(snapshot(),state,mock,sample=(n,n*60))
            self.assertEqual(state['issues'][0]['restored'],n)
        self.assertFalse(advisor.build(snapshot(),state,mock)['issues'])
    def test_advice_invalid(self):
        for obj in [dict(action='run',option=1,verify='access'),dict(action='access',option=9,verify='access'),dict(action='access',option=1,verify='queue')]:
            self.assertNotIn('action',advisor.validate(obj,'access'))
if __name__=='__main__':unittest.main()

class AuditHistory(unittest.TestCase):
    setUp,tearDown,apply=Guard.setUp,Guard.tearDown,Guard.apply
    def test_missing_revision(self):
        import scope3
        self.apply(snapshot(),0,0)
        self.db.execute('delete from bindings')
        self.db.execute("update cycles set lab='{\"row\":0,\"name\":\"test\"}'")
        self.assertIn('nieustalona',scope3.view(self.db)['acts'][0][5])
        self.assertEqual(self.db.execute('select count(*) from bindings').fetchone()[0],0)
    def test_bool_and_missing_id(self):
        self.assertFalse(self.apply(snapshot(),False,0))
        import scope3
        self.assertTrue(scope3.restrict(31,'Bielik','summary',False,{}))
