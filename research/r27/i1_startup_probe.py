"""I1.14: exact retained Windows package startup in three disposable clones.

No live GUI click, process control of active MOON, opening production data,
service start, model inference, or application activation. Shell checks use
the built-in random-token test mutexes, not the live instance mutex.
"""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

BASE_COMMIT='e90e8668a12e1a519bb071f69aa41924b5029ff0'
BASE_MANIFEST='1C32DE9A40DB6AE114DE049EBD25CE3EC86E235ECC1AE9E41D2181B7B910BF79'
SOURCE_COMMIT='37d395b3e876e150f98153a3e8cbfc9b4df5f9d7'
CANDIDATE_MANIFEST='9D9D57E95912F3419FE63E92A71C8BB07D0DA325595B76C67E1871A083D6FE81'
CANDIDATE_EXE='B70F0F031F78BA1FACD3D632331ABA99CEA0CF4DE7255E4294D9754A7920D583'
OPERATOR_MARKER='I1 explicit button / pipe / stale snapshot / HOLD: PASS'
SYNTHETIC_RUN='20000101T000000000000Z'


def clean_check_env(python, shell=False, inherited=None):
    e={k:v for k,v in (os.environ if inherited is None else inherited).items()
       if not k.upper().startswith('MOON_CHECK_')}
    e['MOON_CHECK_PYTHON']=str(python)
    if shell:
        e['MOON_CHECK_SHELL']='1'
    return e


def classify(rc, versions, operator, no_monitor, history_unchanged, shell):
    return rc==0 and no_monitor and history_unchanged and (shell or versions and operator)


def create_fixture(source, root):
    # The fixture module checks its own directory, so copy its exact source to
    # the isolated parent rather than writing into the retained candidate.
    dst=root.parent/'demo_fixture.py'
    shutil.copyfile(source/'demo_fixture.py',dst)
    spec=importlib.util.spec_from_file_location('i1_startup_fixture',dst)
    fixture=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fixture)
    fixture.create(root)


def execute(source, active, reader, work):
    sys.path.insert(0,str(source))
    import check_package as cp
    import upgrade16 as up
    begin=time.monotonic()
    candidate=source/'dist'
    cp.require(source.resolve(strict=True)==source and active.resolve(strict=True)==active
               and work.resolve(strict=True)==work and not work.is_relative_to(active)
               and not work.is_relative_to(source) and not source.is_relative_to(active))
    basepin=cp.fingerprint(active/up.MANIFEST)
    cp.require(basepin==BASE_MANIFEST)
    cp.require(json.loads((active/up.MANIFEST).read_text('utf-8-sig'))['source_commit']==BASE_COMMIT)
    old=up.package(active,basepin,reader)
    verified=cp.verify(source,SOURCE_COMMIT,installed_reader=reader)
    cp.require(verified['manifest']==CANDIDATE_MANIFEST and verified['sha256']==CANDIDATE_EXE)
    new=up.package(candidate,CANDIDATE_MANIFEST,reader)
    cp.require(old[0]==up.PREVIOUS and new[0]==up.NEW)
    cp.require((active/'STOP').is_file() and not (candidate/'runs').exists() and not (candidate/'STOP').exists())
    # This is a read-only dry-run of the eventual exact active-package switch.
    dry_backup=work/'not-created-preflight-backup'
    plan=up.switch(active,candidate,dry_backup,basepin,CANDIDATE_MANIFEST,reader,False)
    dry_ok=not plan['applied'] and not dry_backup.exists() and plan['engine']=='engine16.0.13'
    cp.require(dry_ok)

    def history_snapshot(root, synthetic):
        paths=[root/'STOP']
        if synthetic:
            paths += [root/'runs'/'last.txt',root/'runs'/SYNTHETIC_RUN/'data.sqlite',
                      root/'runs'/SYNTHETIC_RUN/'report.json']
        return tuple(cp.fingerprint(p) for p in paths)

    records={}
    for name,synthetic,shell in (('full',True,False),('shell_history',True,True),('shell_empty',False,True)):
        root=work/name/'dist'
        cp.require(root.parent.resolve().is_relative_to(work) and not root.exists())
        up.copy_set(candidate,root,new[1])
        cp.require(up.package(root,CANDIDATE_MANIFEST,reader)==new)
        if synthetic:
            create_fixture(source,root)
        else:
            (root/'STOP').write_text('isolated shell check\n',encoding='utf8')
        before=history_snapshot(root,synthetic)
        env=clean_check_env(sys.executable,shell)
        started=time.monotonic()
        rc=None
        timed_out=False
        try:
            completed=subprocess.run([str(root/up.EXE),'--check'],cwd=root,env=env,
                                     stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=110)
            rc=completed.returncode
        except subprocess.TimeoutExpired:
            timed_out=True
        current=history_snapshot(root,synthetic)
        no_monitor=not (root/'runs'/'monitor.lock').exists() and (synthetic or not (root/'runs').exists())
        versions=False
        operator=False
        check=root/'check9.txt'
        if not shell and check.is_file():
            marker=check.read_text('utf-8-sig',errors='replace')
            versions=('version 16.0.13 DEV / 1 form / 18 sections / 6 diagnostic tabs / cases, inspector, Hunter, coverage OK / network checks excluded' in marker)
        operator_file=root/'check-i1-operator.txt'
        if operator_file.exists():
            operator=operator_file.read_text('utf-8-sig').strip()==OPERATOR_MARKER
        package_ok=up.package(root,CANDIDATE_MANIFEST,reader)==new
        records[name]=dict(exit_code=rc,timeout=timed_out,
                           elapsed_ms=round((time.monotonic()-started)*1000),
                           history_unchanged=before==current,monitor_not_started=no_monitor,
                           exact_package=package_ok,version_gui_marker=versions,
                           explicit_operator_stale_gate=operator,
                           passed=not timed_out and package_ok and classify(rc,versions,operator,no_monitor,before==current,shell))
        # Never relaunch another test after a timeout; cleanup of the exact
        # isolated test processes is left to the host wrapper if necessary.
        if timed_out:
            break

    active_unchanged=up.package(active,basepin,reader)==old and (active/'STOP').is_file()
    candidate_unchanged=(up.package(candidate,CANDIDATE_MANIFEST,reader)==new
                         and not (candidate/'runs').exists() and not (candidate/'STOP').exists())
    qualified=(len(records)==3 and all(x['passed'] for x in records.values())
               and active_unchanged and candidate_unchanged and dry_ok)
    return dict(schema='R27-I1-startup/1',state='VERIFIED_SCOPED' if qualified else 'HOLD',
                qualified=qualified,tests=records,actual_candidate_exe=CANDIDATE_EXE,
                candidate_manifest=CANDIDATE_MANIFEST,source_commit=SOURCE_COMMIT,
                exact_active_dryrun=dry_ok,active_package_unchanged=active_unchanged,
                retained_candidate_unchanged=candidate_unchanged,active_data_read=False,
                production_activation=False,interactive_operator_click=False,
                elapsed_ms=round((time.monotonic()-begin)*1000))


if __name__=='__main__':
    try:
        print(json.dumps(execute(*(Path(v).resolve(strict=True) for v in sys.argv[1:])),sort_keys=True))
    except Exception as exc:
        import traceback
        frames=[(Path(x.filename).name,x.name,x.lineno) for x in traceback.extract_tb(exc.__traceback__)]
        print(json.dumps(dict(state='HOLD',error_type=type(exc).__name__,frames=frames)))
        sys.exit(1)
