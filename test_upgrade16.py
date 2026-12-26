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

    def test_r27_engines_are_separate_and_keep_both_modules(self):
        for version in (up.PREVIOUS,up.NEW):
            self.assertEqual(up.ENGINE_BY_VERSION[version], 'engine'+version.rsplit('.',1)[0])
            self.assertTrue({'reconstruction27.py','reconstruction_report27.py'} <= up.engine_files(version))
        self.assertNotIn('reconstruction27.py',up.engine_files(up.R22))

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

    def test_same_version_hotfix_and_rollback(self):
        incoming=self.root/'hotfix'
        old_pin=self.old
        self.make(incoming,up.PREVIOUS)
        changed=incoming/up.ENGINE_BY_VERSION[up.PREVIOUS]/'hypotheses_v2.py'
        changed.write_text('fixed')
        meta=json.loads((incoming/up.MANIFEST).read_text())
        meta['engine']['hypotheses_v2.py']=up.fingerprint(changed)
        (incoming/up.MANIFEST).write_text(json.dumps(meta))
        new_pin=up.fingerprint(incoming/up.MANIFEST)
        backup=self.root/'hotfix-backup'
        plan=up.switch(self.current,incoming,backup,old_pin,new_pin,self.reader,True)
        self.assertTrue(plan['hotfix'])
        self.assertEqual((self.current/up.ENGINE_BY_VERSION[up.PREVIOUS]/'hypotheses_v2.py').read_text(),'fixed')
        self.assertEqual(self.history.read_bytes(),b'earlier')
        rollback=self.root/'hotfix-rollback'
        up.switch(self.current,backup,rollback,new_pin,old_pin,self.reader,True)
        self.assertEqual(up.fingerprint(self.current/up.MANIFEST),old_pin)
        self.assertEqual(self.history.read_bytes(),b'earlier')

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

    def remove_fix_modules(self,folder,names):
        meta=json.loads((folder/up.MANIFEST).read_text())
        engine=folder/up.ENGINE_BY_VERSION[meta['ui_version']]
        for name in names:
            (engine/name).unlink()
            del meta['engine'][name]
        (folder/up.MANIFEST).write_text(json.dumps(meta))
        return up.fingerprint(folder/up.MANIFEST)

    def test_pre_fix_16012_forward_and_rollback(self):
        pin=self.remove_fix_modules(self.current,up.FIX_16012)
        self.assertEqual(up.package(self.current,pin,self.reader)[0],up.PREVIOUS)
        up.switch(self.current,self.next,self.backup,pin,self.new,self.reader,True)
        up.switch(self.current,self.backup,self.root/'rollback',self.new,pin,self.reader,True)
        self.assertEqual(up.package(self.current,pin,self.reader)[0],up.PREVIOUS)
        self.assertEqual(self.history.read_bytes(),b'earlier')

    def test_16013_requires_both_fix_files(self):
        for names in ({'evidence_graph_fix.py'},up.FIX_16012):
            with self.subTest(names=names):
                candidate=self.root/('bad-'+str(len(names)))
                self.make(candidate,up.NEW)
                pin=self.remove_fix_modules(candidate,names)
                with self.assertRaises(ValueError):
                    up.package(candidate,pin,self.reader)

    def test_legacy_actual_pair_optional_but_not_partial(self):
        legacy=self.root/'v1611'
        old=self.make(legacy,up.V1611)
        self.assertEqual(up.package(legacy,old,self.reader)[0],up.V1611)
        meta=json.loads((legacy/up.MANIFEST).read_text())
        for name in up.FIX_16012:
            f=legacy/up.ENGINE_BY_VERSION[up.V1611]/name
            f.write_text(name)
            meta['engine'][name]=up.fingerprint(f)
        (legacy/up.MANIFEST).write_text(json.dumps(meta))
        self.assertEqual(up.package(legacy,up.fingerprint(legacy/up.MANIFEST),self.reader)[0],up.V1611)
        partial=self.remove_fix_modules(legacy,{'observation_time_fix.py'})
        with self.assertRaises(ValueError):up.package(legacy,partial,self.reader)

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

    def set_arena(self, folder, data, *, dirty=False, source=None):
        path=folder/up.ARENA_WEB
        path.write_bytes(data)
        meta=json.loads((folder/up.MANIFEST).read_text())
        meta['arena']['arena_web.py']=up.fingerprint(path)
        meta['dirty']=dirty
        if source:meta['source_commit']=source
        (folder/up.MANIFEST).write_text(json.dumps(meta))
        return up.fingerprint(folder/up.MANIFEST)

    def test_exact_arena_transition_and_rollback(self):
        old_hash=up.fingerprint(self.current/up.ARENA_WEB)
        self.new=self.set_arena(self.next,b'new arena')
        new_hash=up.fingerprint(self.next/up.ARENA_WEB)
        with patch.object(up,'ARENA_ORIGINAL',old_hash),patch.object(up,'ARENA_ARTEX',new_hash):
            self.assertEqual(self.switch(False)['changed_shared'],[up.ARENA_WEB])
            self.switch()
            self.assertEqual(up.fingerprint(self.current/up.ARENA_WEB),new_hash)
            up.switch(self.current,self.backup,self.root/'later',self.new,self.old,self.reader,True)
            self.assertEqual(up.fingerprint(self.current/up.ARENA_WEB),old_hash)
            self.assertEqual(self.history.read_bytes(),b'earlier')

    def test_arbitrary_arena_change_rejected(self):
        self.new=self.set_arena(self.next,b'unsupported')
        with self.assertRaises(ValueError):self.switch()
        self.assertFalse(self.backup.exists())

    def test_known_local_recovery_explicit_only(self):
        self.current = self.root/'known-r22'
        self.next = self.root/'known-r27'
        self.make(self.current, up.R22)
        self.make(self.next, up.R27_BASE)
        self.history = self.current/'runs'/'sample'
        self.history.parent.mkdir()
        self.history.write_bytes(b'earlier')
        self.old=self.set_arena(self.current,b'local arena',dirty=True,source=up.R22_PUBLIC_SOURCE)
        self.new=self.set_arena(self.next,b'local arena')
        hotfix_hash=up.fingerprint(self.current/up.ARENA_WEB)
        with patch.object(up,'ARENA_ARTEX',hotfix_hash):
            with self.assertRaises(ValueError):self.switch()
            opts=(self.current,self.next,self.backup,self.old,self.new,self.reader)
            self.assertTrue(up.switch(*opts,recover_local_arena=True)['recovered_local_arena'])
            self.assertTrue(up.switch(*opts,apply=True,recover_local_arena=True)['applied'])
            self.assertEqual(up.package(self.current,self.new,self.reader)[0],up.R27_BASE)
            self.assertEqual(up.package(self.backup,self.old,self.reader,recover_local_arena=True)[0],up.R22)
            self.assertEqual(self.history.read_bytes(),b'earlier')

    def test_local_recovery_rejects_other_dirty_source(self):
        self.current = self.root/'unknown-r22'
        self.make(self.current, up.R22)
        self.old=self.set_arena(self.current,b'local arena',dirty=True,source='unknown')
        self.new=self.set_arena(self.next,b'local arena')
        with patch.object(up,'ARENA_ARTEX',up.fingerprint(self.current/up.ARENA_WEB)):
            with self.assertRaises(ValueError):up.switch(self.current,self.next,self.backup,self.old,self.new,self.reader,recover_local_arena=True)
        self.assertFalse(self.backup.exists())

    def test_exact_arena_rollback_on_locked_exe(self):
        old_hash=up.fingerprint(self.current/up.ARENA_WEB)
        self.new=self.set_arena(self.next,b'new arena')
        new_hash=up.fingerprint(self.next/up.ARENA_WEB)
        old_rename=Path.rename
        def lock(path,dest):
            if path==self.current/up.EXE:raise PermissionError('synthetic')
            return old_rename(path,dest)
        with patch.object(up,'ARENA_ORIGINAL',old_hash),patch.object(up,'ARENA_ARTEX',new_hash),patch.object(Path,'rename',lock):
            with self.assertRaises(PermissionError):self.switch()
        self.assertEqual(up.fingerprint(self.current/up.ARENA_WEB),old_hash)
        self.assertEqual(up.package(self.current,self.old,self.reader)[0],up.PREVIOUS)
        self.assertEqual(self.history.read_bytes(),b'earlier')
