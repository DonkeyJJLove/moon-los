import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import upgrade16 as up


class Upgrade(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        self.current=self.root/'current'
        self.next=self.root/'next'
        self.backup=self.root/'before'
        self.reader=self.root/'installed'
        self.reader.write_bytes(b'installed')
        self.old=self.make(self.current,up.PREVIOUS)
        self.new=self.make(self.next,up.NEW)
        self.history=self.current/'runs'/'sample'
        self.history.parent.mkdir()
        self.history.write_bytes(b'earlier')

    def make(self,p,v):
        def put(name,value):
            f=p/name
            f.parent.mkdir(exist_ok=True,parents=True)
            f.write_bytes(value.encode())
            return up.fingerprint(f)
        pin=up.fingerprint(self.reader)
        assets={k:put(k,k+(v if k=='PODRECZNIK.txt' else '')) for k in up.ASSETS}
        arena={k:put('arena152/'+k,k) for k in up.EXPERIMENT}
        engine_files=up.engine_files(v)
        engine_dir=up.ENGINE_BY_VERSION[v]
        engine={k:put(engine_dir+'/'+k,k+v) for k in engine_files}
        put('ReaderPin.cs','static class ReaderPin { public const string Sha256="'+pin+'"; }')
        data=dict(ui_version=v,release=16,schema=2,dirty=False,engine=engine,assets=assets,arena=arena,
                  exe_sha256=put(up.EXE,v),manual_sha256=assets['PODRECZNIK.txt'],reader_sha256=pin,
                  reader_mode='retain-installed',reader_binary_sha256=put('SecurityCounts.exe',v))
        return put(up.MANIFEST,json.dumps(data))

    def switch(self,apply=True):
        return up.switch(self.current,self.next,self.backup,self.old,self.new,self.reader,apply)

    def test_forward_back_and_again(self):
        self.assertFalse(self.switch(False)['applied'])
        self.assertFalse(self.backup.exists())
        self.switch()
        self.assertEqual((self.current/up.ENGINE_BY_VERSION[up.PREVIOUS]/'monitor3.py').read_text(),'monitor3.py'+up.PREVIOUS)
        self.assertEqual((self.current/up.ENGINE_BY_VERSION[up.NEW]/'monitor3.py').read_text(),'monitor3.py'+up.NEW)
        self.history.write_bytes(b'earlier+later')
        up.switch(self.current,self.backup,self.root/'later',self.new,self.old,self.reader,True)
        up.switch(self.current,self.root/'later',self.root/'again',self.old,self.new,self.reader,True)
        self.assertEqual(self.history.read_bytes(),b'earlier+later')
        self.assertEqual(up.fingerprint(self.current/up.MANIFEST),self.new)

    def test_direct_upgrade_from_16_0_2_preserves_its_engine(self):
        legacy=self.root/'legacy'
        pin=self.make(legacy,up.LEGACY)
        before=(legacy/'engine16'/'monitor3.py').read_bytes()
        plan=up.switch(legacy,self.next,self.root/'legacy-backup',pin,self.new,self.reader,True)
        self.assertTrue(plan['applied'])
        self.assertEqual((legacy/'engine16'/'monitor3.py').read_bytes(),before)
        self.assertEqual((legacy/up.ENGINE_BY_VERSION[up.NEW]/'monitor3.py').read_text(),'monitor3.py'+up.NEW)

    def test_direct_upgrade_from_16_0_3_preserves_its_engine(self):
        older=self.root/'older'
        pin=self.make(older,up.OLDER)
        before=(older/'engine16.0.3'/'monitor3.py').read_bytes()
        plan=up.switch(older,self.next,self.root/'older-backup',pin,self.new,self.reader,True)
        self.assertTrue(plan['applied'])
        self.assertEqual((older/'engine16.0.3'/'monitor3.py').read_bytes(),before)
        self.assertEqual((older/up.ENGINE_BY_VERSION[up.NEW]/'monitor3.py').read_text(),'monitor3.py'+up.NEW)

    def test_all_supported_direction_pairs_preserve_history(self):
        for old in up.VERSIONS:
            for new in up.VERSIONS:
                if old==new:continue
                with self.subTest(old=old,new=new):
                    base=self.root/(old+'-to-'+new);base.mkdir()
                    current=base/'current';incoming=base/'incoming';backup=base/'backup'
                    pin_old=self.make(current,old);pin_new=self.make(incoming,new)
                    history=current/'runs'/'sample';history.parent.mkdir();history.write_bytes(b'original')
                    engine=up.ENGINE_BY_VERSION[old]
                    prior=(current/engine/'monitor3.py').read_bytes()
                    up.switch(current,incoming,backup,pin_old,pin_new,self.reader,True)
                    self.assertEqual((current/engine/'monitor3.py').read_bytes(),prior)
                    self.assertEqual(history.read_bytes(),b'original')
                    self.assertEqual(up.package(current,pin_new,self.reader)[0],new)

    def test_locked_application(self):
        old=Path.rename
        def lock(path,dest):
            if path==self.current/up.EXE:raise PermissionError('synthetic')
            return old(path,dest)
        with patch.object(Path,'rename',lock),self.assertRaises(PermissionError):self.switch()
        self.assertEqual(up.package(self.current,self.old,self.reader)[0],up.PREVIOUS)
        self.assertEqual(self.history.read_bytes(),b'earlier')

    def test_mismatch_refused_before_backup(self):
        (self.next/up.ENGINE_BY_VERSION[up.NEW]/'alarm12.py').write_bytes(b'other')
        with self.assertRaises(ValueError):self.switch()
        self.assertFalse(self.backup.exists())
