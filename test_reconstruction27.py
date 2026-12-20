"""Public synthetic qualification; no operator history or model calls."""
import itertools,random,sqlite3,sys,unittest
from dataclasses import replace
from pathlib import Path
import reconstruction27 as r
from reconstruction_report27 import reconstruction_report
sys.path.insert(0,str(Path(__file__).parent/'research'/'r27'))
from exhaustive import Exhaustive
from legacy_r26043 import Model

def expected(ref,q,w):return tuple(tuple(t) for t in ref.query(q,w))

class Reconstruction(unittest.TestCase):
    def test_all_binary_matrices(self):
        for n in (1,2,3):
            for bits in range(1<<(n*n)):
                counts={x:{y:1 for y in range(n) if bits&(1<<(x*n+y))} for x in range(n)}
                m=r.SparseKernel(counts,cache_limit=7);ref=Exhaustive(counts)
                for a,b in itertools.product(range(n+1),repeat=2):
                    for w in (1,2):
                        for q in ([(17,a,b,1)],[(99,a,b,3),(7,b,a,2)]):
                            self.assertEqual(m.query(q,w),expected(ref,q,w))
                self.assertLessEqual(len(m.cache),7)
    def test_quantization_and_row_order(self):
        for c,q in [({0:{0:10**14+3},1:{1:10**14+2},2:{2:10**14+1},3:{3:10**14}},[(5,4,4,3)]),
                    ({2:{0:7},0:{1:20},1:{2:2}},[(10,0,2,2)])]:
            ref=Exhaustive(c)
            self.assertNotEqual(tuple(tuple(t) for t in Model(c,scale=r.SCALE).query(q,1)),expected(ref,q,1))
            for w in (1,2):self.assertEqual(r.SparseKernel(c).query(q,w),expected(ref,q,w))
    def test_random_drift_and_cache(self):
        rng=random.Random(27009)
        for k in range(100):
            n=rng.randrange(1,19);order=list(range(n));rng.shuffle(order)
            c={x:{y:rng.choice([1,2,100,10**11]) for y in range(n) if rng.random()<.25} for x in order}
            m=r.SparseKernel(c,cache_limit=k%17);ref=Exhaustive(c)
            for _ in range(50):
                q=[(j,rng.randrange(n+3),rng.randrange(n+3),rng.randrange(1,100)) for j in range(rng.randrange(0,7))]
                for w in (1,2):self.assertEqual(m.query(q,w),expected(ref,q,w))
                self.assertLessEqual(len(m.cache),k%17)
    def setUp(self):
        self.c={0:{1:9},1:{0:2}}
        self.g=r.GuardedKernel(self.c,'synthetic','session',4)
        self.e=r.EdgeContext(1,0,1,3,5,11,12)
        self.f=r.Frame(self.g.binding,8,12,1,(self.e,))
    def test_binding_and_epoch(self):
        good=self.g.query(self.f);self.assertEqual(good.status,'RANKED_NOT_ATTRIBUTED')
        self.assertEqual(good.ranks,expected(Exhaustive(self.c),[(1,0,1,3)],1))
        self.assertEqual(self.g.query(self.f),good)
        other=r.GuardedKernel(self.c,'synthetic','session',4)
        self.assertEqual(other.query(self.f).status,'HOLD')
        next_binding=self.g.replace({1:{0:2},0:{1:9}},'synthetic','session',4)
        self.assertEqual(next_binding.model_digest,self.f.binding.model_digest)
        self.assertEqual(self.g.query(self.f).status,'HOLD')
        self.assertEqual(self.g.query(replace(self.f,binding=next_binding)).ranks,good.ranks)
    def test_reject_invalid_frame(self):
        for f in [None,replace(self.f,binding=replace(self.f.binding,generation=True)),
            replace(self.f,binding=replace(self.f.binding,training_cutoff=4.0)),
            replace(self.f,decision_time=11),replace(self.f,target_time=13),
            replace(self.f,width=True),replace(self.f,width=3),replace(self.f,purpose='PREDICTION'),
            replace(self.f,contexts=()),replace(self.f,contexts=(self.e,self.e)),
            replace(self.f,contexts=(replace(self.e,object_id=True),)),
            replace(self.f,contexts=(replace(self.e,distance=0),)),
            replace(self.f,contexts=(replace(self.e,available_at=10),)),
            replace(self.f,contexts=tuple(replace(self.e,object_id=i) for i in range(65))),
            replace(self.f,contexts=[self.e])]:
            self.assertEqual(self.g.query(f).status,'HOLD')
            self.assertIsNone(self.g.query(f).ranks)
    def test_model_invalid_and_snapshot(self):
        result=self.g.query(self.f);self.c[0][1]=100
        self.assertEqual(self.g.query(self.f),result)
        for c in [{},{True:{}},{1:{}},{0:{1:1}},{0:{0:True}},{0:{0:10**15+1}},{i:{} for i in range(513)}]:
            with self.assertRaises(ValueError):self.g.replace(c,'synthetic','session',4)
        with self.assertRaises(ValueError):self.g.replace(self.c,'synthetic','session',3)
        self.assertEqual(self.g.query(self.f),result)
    def test_middle_once(self):
        n=27;c={x:{(x+1)%n:1+x,x:1} for x in range(n)}
        m=r.SparseKernel(c,cache_limit=1);ref=Exhaustive(c)
        for a,b in itertools.product(range(n),repeat=2):
            q=[(1,a,b,3)]
            self.assertEqual(m.query(q,2),expected(ref,q,2))
        self.assertEqual(m.ops['middle_edge_visits'],2*n)
    def test_monitor_report_preserves_authority_and_history(self):
        import monitor3 as m
        with sqlite3.connect(':memory:') as db:
            m.init(db);db.execute('insert into config values(1,1,1000)')
            before=db.total_changes
            base=m.summary(db);actual=m.summary(db,reconstruction_kernel=self.g,reconstruction_frame=self.f)
            self.assertEqual(base['reconstruction_r27']['status'],'HOLD')
            self.assertEqual(actual['reconstruction_r27']['status'],'RANKED_NOT_ATTRIBUTED')
            self.assertEqual(actual['reconstruction_r27']['authority'],'advisory_only')
            self.assertEqual(actual['reconstruction_r27']['origin'],'experimental_unverified')
            self.assertEqual(base.pop('reconstruction_r27')['ranks'],None)
            actual.pop('reconstruction_r27')
            self.assertEqual(actual,base);self.assertEqual(db.total_changes,before)
    def test_reorder_receipt_and_epoch(self):
        e2=replace(self.e,object_id=2)
        f=replace(self.f,contexts=(self.e,e2));g=replace(f,contexts=(e2,self.e))
        self.assertNotEqual(self.g.query(f).frame_digest,self.g.query(g).frame_digest)
    def test_guard_drift(self):
        for i in range(1,20):
            c={0:{1:i},1:{0:20-i}}
            old=self.f
            b=self.g.replace(c,'synthetic','session',4+i%1)
            self.f=replace(old,binding=b)
            self.assertEqual(self.g.query(old).status,'HOLD')
            self.assertEqual(self.g.query(self.f).ranks,expected(Exhaustive(c),[(1,0,1,3)],1))
