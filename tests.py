import unittest,sqlite3
from unittest.mock import patch
from contextlib import closing
import monitor3 as m
def source(c):
    return [dict(ok=True,to=x+1,count=1,groups={'7/4':1},gap=False,more=False) for x in c]
def respond(port,data):
    r=data['lab']
    return {'host':0,'lab':next((k for k,a,b in r if a!=b and b is not None),-1 if any(b is None for k,a,b in r) else 0)}
class Test(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:');m.init(self.db)
        self.db.execute('insert into config values(1,1,1000)')
    def tearDown(self): self.db.close()
    def test_soak(self):
        with patch.object(m,'collect',source),patch.object(m,'classify',respond):
            for i in range(4320):m.cycle(self.db)
        s=m.summary(self.db)
        self.assertEqual((s['events'],s['lab_ok'],s['ai_ok'],s['alerts']),([4320]*4,4320,4320,0))
        self.assertEqual(self.db.execute('select count(*) from reviewed').fetchone()[0],1440)
        self.assertEqual(self.db.execute('pragma integrity_check').fetchone()[0],'ok')
    def test_bad_votes(self):
        with patch.object(m,'collect',source),patch.object(m,'classify',return_value={'host':0,'lab':0}):
            for _ in range(6):m.cycle(self.db)
        self.assertEqual(self.db.execute('select i from reviewed order by i').fetchall(),[(0,),(5,)])
    def test_missing(self):
        with patch.object(m,'collect',side_effect=TimeoutError),patch.object(m,'classify',return_value={}):
            m.cycle(self.db)
        s=m.summary(self.db)
        self.assertEqual((s['gaps'],s['alerts'],s['ai_ok']),(1,1,0))
        self.assertEqual(self.db.execute('select count(*) from reviewed').fetchone()[0],0)
    def test_priority(self):
        a=source([0]*4)
        for ix,key,prio in [(0,'30/2',1),(3,'55/1',2),(2,'1116/4',3)]:
            a[ix]['groups'][key]=1
            self.assertEqual(m.priority(m.signals(a)),prio)
    def test_resume(self):
        with patch.object(m,'collect',side_effect=source) as calls,patch.object(m,'classify',respond):
            m.cycle(self.db);m.init(self.db);m.cycle(self.db)
            self.assertEqual(calls.call_args_list[1].args[0],[0]*4)
    def test_disagree(self):
        with patch.object(m,'collect',source),patch.object(m,'classify',side_effect=lambda p,d:dict(host=0,lab=int(p==8772))):
            m.cycle(self.db)
        s=m.summary(self.db)
        self.assertEqual((s['lab_ok'],s['ai_ok']),(1,0))
if __name__=='__main__':unittest.main()
