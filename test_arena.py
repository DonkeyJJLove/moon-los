import http.client,json,re,random,subprocess,sys,tempfile,time,unittest
from pathlib import Path
from urllib.parse import urlencode
from arena_observer import evaluate,project,validate
from arena_trial import sample,trial,score
from arena_view import snapshot

class Arena(unittest.TestCase):
    def test_isolation(self):
        for k in range(1,21):
            x=sample(k,random.Random(k))
            validate(x)
            with self.assertRaises(ValueError):validate(dict(x,expected=0))
            with self.assertRaises(ValueError):validate(dict(x,scenario='T01'))
    def test_evidence(self):
        x=sample(1,random.Random(1))
        a=project([(1,'t',x)])
        self.assertEqual(a,project([(1,'t',x)]))
        self.assertFalse(a['alerts'])
        self.assertEqual(evaluate(x),evaluate(dict(x,load=2)))
        b=project([(1,'t',dict(x,history='done'))])
        for name in ('alerts','hunter'):
            self.assertEqual(b[name][0]['rule'],'status')
        self.assertEqual(evaluate(dict(x,history=None))[0],-1)
        self.assertEqual(evaluate(dict(x,previous='done')),(1,'cycle'))
    def test_freeze(self):
        with tempfile.TemporaryDirectory() as td:
            a,b=Path(td)/'a',Path(td)/'b'
            self.assertEqual(trial(a,100,2)['hashes'],trial(b,100,2)['hashes'])
            (b/'sealed').write_text('0')
            with self.assertRaises(ValueError):score(b)
    def test_service(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)
            proc=subprocess.Popen([sys.executable,'-I','-S','-B',str(Path(__file__).with_name('arena_host.py')),td])
            try:
                for _ in range(100):
                    if (p/'state.json').exists():break
                    time.sleep(.05)
                addr=snapshot(p)['address']
                def get(path='/',data=None):
                    c=http.client.HTTPConnection(addr,timeout=5)
                    try:
                        c.request('POST' if data else 'GET',path,urlencode(data) if data else None,{'Content-Type':'application/x-www-form-urlencoded'})
                        r=c.getresponse()
                        return r.status,r.read().decode()
                    finally:c.close()
                token=re.search('name="token" value="([^"]+)',get()[1])[1]
                self.assertEqual(get('/health'),(200,'OK'))
                self.assertEqual(get('/',dict(token=token,title='Demo')), (303,''))
                self.assertEqual(get('/',dict(token=token,key=3)), (303,''))
                self.assertIn('W toku',get('/?q=Demo')[1])
                self.assertEqual(json.loads(get('/report')[1])['working'],1)
                self.assertEqual(get('/missing')[0],404)
                time.sleep(1.2)
            finally:
                (p/'stop').touch()
                proc.wait(timeout=8)
            data=snapshot(p)
            self.assertEqual(len(data['tabs'][3]),7)
            self.assertEqual(data['alerts'],1)
            self.assertGreaterEqual(data['hunter'],1)
            self.assertEqual(snapshot(p)['tabs'][3],data['tabs'][3])
    def test_pins(self):
        import hashlib
        root=Path(__file__).parent
        src=(root/'Arena.cs').read_text(encoding='utf8')
        for p in root.glob('arena_*.py'):
            self.assertIn(p.name+'|'+hashlib.sha256(p.read_bytes()).hexdigest().upper(),src)

    def test_real_projection_change(self):
        from arena_web import open_store,observation
        from arena_watch import observe
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)
            db=open_store(p)
            from arena_web import now
            t=now()
            x=observation(db,1,None,200,25)
            x.update(depth=20)
            # Same HTTP status, latency and count. Only the recorded business state differs.
            with db:
                for payload in [x,dict(x,history='done')]:
                    db.execute('insert into telemetry(utc,payload) values(?,?)',(t,json.dumps(payload)))
            db.close()
            (p/'drain').touch()
            observe(p)
            a=snapshot(p)
            self.assertEqual(a['tabs'][3][0][1],'Stan różni się od historii')
            self.assertEqual(a['tabs'][3][1][1],'Warunki spełnione')
            self.assertEqual((a['alerts'],a['hunter']),(1,1))
            observe(p)
            self.assertEqual(a['tabs'][3],snapshot(p)['tabs'][3])
