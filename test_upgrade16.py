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
        self.old=self.make(self.current,up.OLD)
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
        engine={k:put('engine16/'+k,k+v) for k in up.ENGINE if v==up.NEW or k not in up.ADDED}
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
        self.assertEqual((self.current/'engine16'/'monitor3.py').read_text(),'monitor3.py'+up.OLD)
        self.history.write_bytes(b'earlier+later')
        up.switch(self.current,self.backup,self.root/'later',self.new,self.old,self.reader,True)
        up.switch(self.current,self.root/'later',self.root/'again',self.old,self.new,self.reader,True)
        self.assertEqual(self.history.read_bytes(),b'earlier+later')
        self.assertEqual(up.fingerprint(self.current/up.MANIFEST),self.new)
    def test_locked_application(self):
        old=Path.rename
        def lock(path,dest):
            if path==self.current/up.EXE:raise PermissionError('synthetic')
            return old(path,dest)
        with patch.object(Path,'rename',lock),self.assertRaises(PermissionError):self.switch()
        self.assertEqual(up.package(self.current,self.old,self.reader)[0],up.OLD)
        self.assertEqual(self.history.read_bytes(),b'earlier')
    def test_mismatch_refused_before_backup(self):
        (self.next/'engine16'/'alarm12.py').write_bytes(b'other')
        with self.assertRaises(ValueError):self.switch()
        self.assertFalse(self.backup.exists())
