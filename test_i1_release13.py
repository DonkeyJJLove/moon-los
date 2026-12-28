"""Version 16.0.13 is a separate pinned engine, never an old directory."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import check_package as package
import upgrade16 as up

ROOT=Path(__file__).resolve().parent


class Release13(unittest.TestCase):
    def test_version_and_engine_contract(self):
        self.assertEqual(up.NEW,'16.0.13.0')
        self.assertEqual(up.PREVIOUS,'16.0.12.0')
        self.assertEqual(up.ENGINE_BY_VERSION[up.NEW],'engine16.0.13')
        source=(ROOT/'Version15.cs').read_text(encoding='utf8')
        self.assertIn('AssemblyVersion("'+up.NEW+'")',source)
        self.assertIn('AssemblyFileVersion("'+up.NEW+'")',source)
        self.assertIn("meta['ui_version']=='"+up.NEW+"'",(ROOT/'check_package.py').read_text(encoding='utf8'))
        method=(ROOT/'Los.cs').read_text(encoding='utf8').split('internal static string EngineFolder',1)[1].split('internal static bool Verified',1)[0]
        self.assertIn('return path;',method)
        self.assertNotIn('Path.Combine(dir,"engine16")',method)

    def test_all_pins_and_secondary_reader_pins(self):
        pins=dict(re.findall(r'\{"([^"]+)","([a-f0-9]{64})"\}',(ROOT/'Pins3.cs').read_text(encoding='utf8')))
        self.assertEqual(set(pins),package.ENGINE|{'events.ps1','Los.ico'})
        for name,digest in pins.items():
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),digest,name)
        for source,name in (('Care.cs','health10.py'),('Alert.cs','alarm12.py'),('Studio.cs','observe5.py')):
            self.assertIn(pins[name].upper(),(ROOT/source).read_text(encoding='utf8'))

    def test_modules_resolve_shared_root_from_new_engine(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td).resolve()
            engine=root/'engine16.0.13'
            engine.mkdir()
            for name in package.ENGINE:
                shutil.copyfile(ROOT/name,engine/name)
            code=("import sys,json; sys.path.insert(0,sys.argv[1]); "
                  "import monitor3,observe5,health10,alarm12; "
                  "print(json.dumps([str(m.ROOT) for m in (monitor3,observe5,health10,alarm12)]))")
            result=subprocess.check_output([sys.executable,'-I','-S','-B','-c',code,str(engine)],text=True)
            self.assertEqual(json.loads(result),[str(root)]*4)
            self.assertIn('"engine16.0.13"',(engine/'scope3.py').read_text(encoding='utf8'))


if __name__=='__main__':
    unittest.main()
