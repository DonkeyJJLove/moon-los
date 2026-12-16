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
        self.assertEqual(sorted(int(v) for row in items for v in row.split(',')),list(range(18)))
        labels=re.findall(r'"([^"]+)"',re.search(r'labels9=\{(.*?)\}',nav)[1])
        self.assertEqual(len(set(labels)),18)
        for file,key,caption in [('Arena.cs','ArenaPage','ARENA WWW'),('Hunter.cs','HunterPage','Zero-Day Hunter')]:
            page=int(re.search(r'const int '+key+r'=(\d+)',(ROOT/file).read_text(encoding='utf-8'))[1])
            self.assertEqual(labels[page],caption)
        self.assertEqual([labels[int(x)] for x in items[0].split(',')][:4],
                         ['Pulpit','Alerty','Zero-Day Hunter','ARENA WWW'])
        self.assertEqual(labels[16],'Podręcznik')
        self.assertEqual(labels[14],'Alerty')
    def test_no_fictional_alert_entry(self):
        src='\n'.join(f.read_text(encoding='utf-8') for f in ROOT.glob('*.cs'))
        self.assertNotRegex(src,r'BuildDemo|Symuluj alert AI|Symulacja alertu AI|PRZYKŁAD FIKCYJNY')
        self.assertIn('notice.detail.Click+=(s,e)=>OpenPage(14)',src)
    def test_shared_detail_tables_and_tabs(self):
        src='\n'.join(f.read_text(encoding='utf-8') for f in ROOT.glob('*.cs'))
        self.assertNotRegex(src,r'new (?:ListView|TabControl)\s*[\(\{]')
        self.assertIn('CheckTablePainting();',src)
        self.assertIn('CheckPartialRepaint(list,row);',src)
        self.assertIn('class DetailTable:ListView',src)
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

    def test_row_routes(self):
        def read(name):
            return (ROOT/name).read_text(encoding="utf-8")
        inspector=read("Inspector.cs")
        basic=set(re.findall(r'Grid\("([a-z]+)"',read("Cockpit.cs")+read("Alert.cs")))
        basic.remove("alarms")
        self.assertIn("alerts.SelectedIndexChanged",read("Alert.cs"))
        self.assertIn('if(pair.Key!="alarms")BindList',inspector)
        extra=re.findall(r'\b(\w+)\s*=\s*(?:Table|Grid)\(',read("Studio.cs")+read("Live.cs")+read("Care.cs"))
        bound=re.findall(r'Inspectors\(\)\{return new\[\]\{([^}]+)',inspector)
        self.assertCountEqual(extra,','.join(bound).split(','))
        keys=re.search(r'var keys=new\[\]\{([^}]+)',inspector)[1].replace('"','').split(',')
        self.assertEqual(len(keys),len(extra))
        self.assertCountEqual(list(basic)+keys,re.findall(r'case "(\w+)":',inspector))
        self.assertIn("list.MouseClick",inspector)
        self.assertIn("Keys.Enter",inspector)
        self.assertIn("agents/README.md",read("AGENTS.md"))
        self.assertIn("flowchart TD",read("agents/README.md"))
    def test_hunter_contract(self):
        src=(ROOT/'Hunter.cs').read_text(encoding="utf-8")
        for marker in ('CaseKey(batch.run','queue.MouseClick','Keys.Enter','CheckHunter','OpenHunterCase','CanUse(preview)','PickPoint'):
            self.assertIn(marker,src)
        self.assertIn('Hunter.cs',(ROOT/'build.ps1').read_text(encoding="utf-8"))
        self.assertNotIn('Process.Start',src)

    def test_release_title_linked_to_assembly(self):
        title=(ROOT/'Cockpit.cs').read_text(encoding='utf-8')
        release=(ROOT/'Version15.cs').read_text(encoding='utf-8')
        check=(ROOT/'Los.cs').read_text(encoding='utf-8')
        self.assertIn('Text=ReleaseInfo.WindowTitle',title)
        self.assertIn('GetName().Version.Major',release)
        self.assertIn('v.Text!=ReleaseInfo.WindowTitle',check)
        self.assertIn('FileMajorPart!=ReleaseInfo.Major',check)
