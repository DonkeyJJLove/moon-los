"""I1.13: actual Windows packages, isolated upgrade / rollback / re-upgrade.

The active installation is a read-only source of verified package bytes.
Never copy real runs, diagnostics, model-local or operator drafts. Create
synthetic history and test that it survives all transitions. No GUI launch,
service control, source interruption, or installed application mutation.
"""
import json
from pathlib import Path
import sys
import tempfile
import time

SOURCE=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(SOURCE))
import check_package as cp
import upgrade16 as up
import demo_fixture

BASE_MANIFEST='1C32DE9A40DB6AE114DE049EBD25CE3EC86E235ECC1AE9E41D2181B7B910BF79'
BASE_COMMIT='e90e8668a12e1a519bb071f69aa41924b5029ff0'


def data_snapshot(root):
    files={}
    for name in ('runs','diagnostics','model-local','STOP'):
        folder=root/name
        if folder.is_file():
            files[name]=cp.fingerprint(folder)
        elif folder.is_dir():
            for child in folder.rglob('*'):
                cp.require(child.resolve(strict=True)==child)
                if child.is_file():
                    files[child.relative_to(root).as_posix()]=cp.fingerprint(child)
        else:
            raise ValueError('missing synthetic data')
    return files


def engine_unchanged(root, files, engine):
    names={k:v for k,v in files.items() if k.startswith(engine+'/')}
    return bool(names) and all(cp.fingerprint(root/k)==v for k,v in names.items())


def execute(active,reader,head):
    started=time.monotonic()
    candidate=SOURCE/'dist'
    cp.require(active.resolve(strict=True)==active and candidate.resolve(strict=True)==candidate)
    cp.require(not candidate.is_relative_to(active) and not active.is_relative_to(SOURCE))
    cp.require((active/'STOP').is_file())
    old_pin=cp.fingerprint(active/up.MANIFEST)
    cp.require(old_pin==BASE_MANIFEST)
    old_meta=json.loads((active/up.MANIFEST).read_text('utf-8-sig'))
    cp.require(old_meta['source_commit']==BASE_COMMIT)
    old,old_files,old_engine=up.package(active,old_pin,reader)
    cp.require(old==up.PREVIOUS)
    verification=cp.verify(SOURCE,head,installed_reader=reader)
    new_pin=verification['manifest']
    new,new_files,new_engine=up.package(candidate,new_pin,reader)
    cp.require(new==up.NEW and old_engine!=new_engine)
    # Isolated sibling of the source checkout, under the managed job directory.
    # No production data paths are opened or copied by the test.
    with tempfile.TemporaryDirectory(prefix='rollback-proof-',dir=SOURCE.parent) as td:
        base=Path(td).resolve()
        target=base/'target'
        backup=base/'before'
        after=base/'after-forward'
        again=base/'after-rollback'
        up.copy_set(active,target,old_files)
        demo_fixture.create(candidate)
        # Only the just-created synthetic history leaves the candidate package.
        (candidate/'runs').rename(target/'runs')
        (candidate/'STOP').rename(target/'STOP')
        (target/'diagnostics'/'cases').mkdir(parents=True)
        (target/'diagnostics'/'cases'/'synthetic.json').write_text('{"schema":1,"note":"synthetic"}')
        (target/'diagnostics'/'references').mkdir()
        (target/'diagnostics'/'references'/'synthetic.json').write_text('{"schema":1}')
        (target/'model-local').mkdir()
        marker=target/'model-local'/'synthetic-note.txt'
        marker.write_text('before')
        initial=data_snapshot(target)
        cp.require(cp.rollback_barriers(target,16)==[])
        plan=up.switch(target,candidate,backup,old_pin,new_pin,reader,False)
        dry=(not plan['applied'] and not backup.exists() and initial==data_snapshot(target)
             and up.package(target,old_pin,reader)[0]==old)
        cp.require(dry)
        forward=up.switch(target,candidate,backup,old_pin,new_pin,reader,True)
        forward_ok=(forward['applied'] and up.package(target,new_pin,reader)[0]==new
                    and engine_unchanged(target,old_files,old_engine)
                    and initial==data_snapshot(target) and cp.rollback_barriers(target,16)==[])
        cp.require(forward_ok)
        # Simulate later user material. Rollback must not restore old user data.
        marker.write_text('before+after')
        later=data_snapshot(target)
        rollback=up.switch(target,backup,after,new_pin,old_pin,reader,True)
        rollback_ok=(rollback['applied'] and up.package(target,old_pin,reader)[0]==old
                     and engine_unchanged(target,new_files,new_engine)
                     and later==data_snapshot(target) and cp.rollback_barriers(target,16)==[])
        cp.require(rollback_ok)
        reforward=up.switch(target,after,again,old_pin,new_pin,reader,True)
        reforward_ok=(reforward['applied'] and up.package(target,new_pin,reader)[0]==new
                      and engine_unchanged(target,old_files,old_engine)
                      and later==data_snapshot(target) and cp.rollback_barriers(target,16)==[])
        cp.require(reforward_ok)
        final_active=up.package(active,old_pin,reader)
        unchanged=(final_active==(old,old_files,old_engine) and (active/'STOP').is_file())
        cp.require(unchanged)
        cp.require(up.package(candidate,new_pin,reader)[0]==new)
        return dict(schema='R27-I1-release-probe/1',state='VERIFIED_SCOPED',
                    version=new,previous=old,source=head,package=verification,
                    active_package_unchanged=unchanged,active_data_read=False,
                    actual_package_roundtrip=True,dry_run=dry,forward=forward_ok,
                    rollback=rollback_ok,reforward=reforward_ok,
                    preserved_synthetic_files=len(initial),post_upgrade_material_preserved=True,
                    engine_retention=True,rollback_barriers=[],candidate_package_clean=not (candidate/'runs').exists(),
                    no_gui_launch=True,production_activation=False,elapsed_ms=round((time.monotonic()-started)*1000))


if __name__=='__main__':
    try:
        print(json.dumps(execute(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]),sort_keys=True))
    except Exception as exc:
        import traceback
        frames=[(Path(x.filename).name,x.name,x.lineno) for x in traceback.extract_tb(exc.__traceback__)]
        print(json.dumps(dict(state='HOLD',error_type=type(exc).__name__,frames=frames)))
        sys.exit(1)
