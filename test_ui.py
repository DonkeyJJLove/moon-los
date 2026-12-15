from pathlib import Path
import hashlib,re,unittest
ROOT=Path(__file__).resolve().parent
class Structure(unittest.TestCase):
    def test_single_window(self):
        src='\n'.join(f.read_text(encoding='utf-8') for f in ROOT.glob('*.cs'))
        self.assertEqual(re.findall(r'class\s+(\w+)\s*:\s*Form\b',src),['Tray'])
        self.assertNotIn('.ShowDialog(',src)
        self.assertNotIn('new Form{',src)
        self.assertEqual(src.count('new NotifyIcon('),1)
    def test_navigation(self):
        nav=(ROOT/'Navigation.cs').read_text(encoding='utf-8')
        items=re.findall(r'group\(".*?",new\[\]\{([\d,]+)\}',nav)
        self.assertEqual(sorted(int(v) for row in items for v in row.split(',')),list(range(17)))
    def test_pins(self):
        for name,value in re.findall(r'\{"(.*?)","([\da-f]{64})"\}',(ROOT/'Pins3.cs').read_text(encoding='utf-8')):
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),value)
        for source,target in [('observe5.py','Studio.cs'),('health10.py','Care.cs'),('alarm12.py','Alert.cs')]:
            self.assertIn(hashlib.sha256((ROOT/source).read_bytes()).hexdigest().upper(),(ROOT/target).read_text(encoding='utf-8'))
    def test_security_session(self):
        ui=(ROOT/'Los.cs').read_text(encoding='utf-8')
        auth=(ROOT/'Bound.cs').read_text(encoding='utf-8')
        self.assertIn('"session "+owner',auth)
        self.assertIn('owner!=await Task.Run(()=>MonitorId())',auth)
        self.assertIn('if(i==3){SecuritySummary();return;}',ui)
        self.assertIn('studio.Finish();Detach()',ui)
        self.assertIn('studio.PauseFeeds();Revoke()',ui)
        self.assertIn('RestoreReader()',ui)
