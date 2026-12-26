"""Install or roll back a 16.0.2–16.0.13 UI without opening, moving or restoring user data.

Inputs are separately authenticated SHA256 fingerprints of complete manifests.
No process control, online downloads, setup of readers, or changes to permissions.
"""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import shutil
import uuid
from check_package import ENGINE, ASSETS, EXPERIMENT, require, fingerprint

NEW = '16.0.13.0'
PREVIOUS = '16.0.12.0'
V1611 = '16.0.11.0'
V1610 = '16.0.10.0'
R27_BASE = '16.0.9.0'
R22 = '16.0.8.0'
R21 = '16.0.7.0'
S2G = '16.0.6.0'
V1605 = '16.0.5.0'
EARLIER = '16.0.4.0'
OLDER = '16.0.3.0'
LEGACY = '16.0.2.0'
VERSIONS = (LEGACY, OLDER, EARLIER, V1605, S2G, R21, R22, R27_BASE, V1610, V1611, PREVIOUS, NEW)
ENGINE_BY_VERSION = {
    LEGACY: 'engine16',
    OLDER: 'engine16.0.3',
    EARLIER: 'engine16.0.4',
    V1605: 'engine16.0.5',
    S2G: 'engine16.0.6',
    R21: 'engine16.0.7',
    R22: 'engine16.0.8',
    R27_BASE: 'engine16.0.9',
    V1610: 'engine16.0.10',
    V1611: 'engine16.0.11',
    PREVIOUS: 'engine16.0.12',
    NEW: 'engine16.0.13',
}
ADDED = {'window_analysis.py', 'layer_evidence.py', 'hypotheses_v2.py', 'window_analysis.schema.json'}
FIX_16012 = {'evidence_graph_fix.py','observation_time_fix.py'}
def engine_files(version):
    require(version in VERSIONS)
    files=set(ENGINE)
    if version not in (NEW,PREVIOUS,V1611,V1610,R27_BASE):files-={'reconstruction27.py','reconstruction_report27.py'}
    if version not in (NEW,PREVIOUS,V1611,V1610,R27_BASE,R22):files={f for f in files if not f.startswith('causal22_')}
    if version not in (NEW,PREVIOUS,V1611,V1610,R27_BASE,R22,R21):files={f for f in files if not (f=='causal21.py' or f.startswith('causal_'))}
    if version not in (NEW,PREVIOUS):files-=FIX_16012
    if version==LEGACY:files-=ADDED
    return files

MANIFEST = 'build-manifest.json'
EXE = 'MOON-LOS.exe'
ARENA_WEB = 'arena152/arena_web.py'
ARENA_ORIGINAL = '4148823004A9EEAA0009C47C0DDEBD4FD100A00B7CBFD5E47E73686C6FCC4701'
ARENA_ARTEX = 'B64A0D43E34BE10E3552F36A2B1B28705DCC98400676BD3B94554B7847A8ED22'
R22_PUBLIC_SOURCE = '7509300a9b597f6f0f1b78853f705af506b3abf6'


def package(folder, pin, reader, *, recover_local_arena=False):
    require(folder.is_dir() and folder.resolve(strict=True) == folder.absolute())
    file = folder / MANIFEST
    require(fingerprint(file) == pin.upper())
    meta = json.loads(file.read_text('utf-8-sig'))
    ver = meta['ui_version']
    require(meta['schema'] == 2 and ver in VERSIONS)
    if meta['dirty'] is not False:
        # Explicit recovery of the known previous local Arena build only.
        # The supplied manifest pin attests bytes, not a clean source revision.
        require(recover_local_arena is True and meta['dirty'] is True
                and ver == R22 and meta.get('source_commit') == R22_PUBLIC_SOURCE
                and meta.get('arena',{}).get('arena_web.py') == ARENA_ARTEX)
    require(meta['release'] == 16 and meta['reader_mode'] == 'retain-installed')
    require(fingerprint(reader) == meta['reader_sha256'])
    require(meta['manual_sha256'] == meta['assets']['PODRECZNIK.txt'])
    pin_code = 'static class ReaderPin { public const string Sha256="'+meta['reader_sha256']+'"; }'
    files = {EXE:meta['exe_sha256'], MANIFEST:pin.upper(), 'SecurityCounts.exe':meta['reader_binary_sha256'],
             'ReaderPin.cs':sha256(pin_code.encode('ascii')).hexdigest().upper()}
    engine = ENGINE_BY_VERSION[ver]
    expected_engine = engine_files(ver)
    if ver == PREVIOUS and set(meta['engine']) == expected_engine-FIX_16012:
        # The 16.0.12 pre-hotfix build remains a valid rollback input.
        expected_engine = expected_engine-FIX_16012
    elif ver not in (NEW,PREVIOUS) and set(meta['engine']) == expected_engine|FIX_16012:
        # Preserve acceptance of explicitly pinned legacy packages containing
        # both added files; never accept only one or omit them in 16.0.13.
        expected_engine = expected_engine|FIX_16012
    if not (folder/engine).is_dir() and ver == LEGACY:
        engine = 'engine16'
    for key, sub, expected in [('assets', '', ASSETS), ('arena', 'arena152', EXPERIMENT),
                               ('engine', engine, expected_engine)]:
        require(set(meta[key]) == expected)
        if sub:
            require({p.name for p in (folder/sub).iterdir()} == expected)
        for name, value in meta[key].items():
            files[(sub+'/' if sub else '')+name] = value
    for name, value in files.items():
        require(fingerprint(folder/name) == value)
    return ver, files, engine


def copy_set(src, dst, files):
    dst.mkdir(parents=True, exist_ok=False)
    for name, value in files.items():
        target = dst/name
        target.parent.mkdir(exist_ok=True)
        with (src/name).open('rb') as f, target.open('xb') as g:
            shutil.copyfileobj(f, g)
        require(fingerprint(target) == value)


def switch(target, incoming, backup, current_pin, incoming_pin, reader, apply=False, recover_local_arena=False):
    for p in (target, incoming, backup):
        require(p.is_absolute() and p.resolve() == p)
    for p in (target, incoming):
        require(not backup.is_relative_to(p) and not p.is_relative_to(backup))
    require(not incoming.is_relative_to(target) and not target.is_relative_to(incoming))
    require(not backup.exists() and not reader.resolve().is_relative_to(target))
    version, old, engine = package(target, current_pin, reader, recover_local_arena=recover_local_arena)
    wanted, new, source = package(incoming, incoming_pin, reader)
    same_version = wanted == version
    require(not same_version or new != old)
    dest = ENGINE_BY_VERSION[wanted]
    old_engine={k[len(engine)+1:]:v for k,v in old.items() if k.startswith(engine+'/')}
    new_engine={k[len(source)+1:]:v for k,v in new.items() if k.startswith(source+'/')}
    expected_engine=set(old_engine if same_version else new_engine)
    if (target/dest).exists():
        require({p.name for p in (target/dest).iterdir()} == expected_engine)
        expected = old_engine if same_version else new_engine
        for n in expected_engine:
            require(fingerprint(target/dest/n) == expected[n])
    else:
        require(not same_version and source == dest)
    shared = [k for k in new if k.startswith('arena152/') or k in ('events.ps1','Los.ico','ReaderPin.cs')]
    changed_shared = [n for n in shared if new[n] != old[n]]
    # Only the two reviewed Arena byte sequences may replace one another.
    require(all(n == ARENA_WEB and {old[n],new[n]} == {ARENA_ORIGINAL,ARENA_ARTEX}
                for n in changed_shared))
    if recover_local_arena:
        require(version == R22 and wanted == R27_BASE and old[ARENA_WEB] == new[ARENA_WEB] == ARENA_ARTEX)
    plan = dict(previous=version, installed=wanted, engine=dest, backup=str(backup), applied=False, hotfix=same_version, changed_shared=changed_shared, recovered_local_arena=recover_local_arena)
    if not apply:
        return plan
    stage = target/('.package-'+uuid.uuid4().hex)
    replaced = []
    installed_engine = False
    replaced_engine = None
    copy_set(target, backup, old)
    package(backup, current_pin, reader, recover_local_arena=recover_local_arena)
    copy_set(incoming, stage, new)
    package(stage, incoming_pin, reader)
    require(package(target, current_pin, reader, recover_local_arena=recover_local_arena)[1] == old)
    try:
        if same_version:
            replaced_engine=stage/'previous'/dest
            replaced_engine.parent.mkdir(parents=True,exist_ok=True)
            (target/dest).rename(replaced_engine)
            (stage/source).rename(target/dest)
        elif not (target/dest).exists():
            (stage/source).rename(target/dest)
            installed_engine = True
        for n in ('SecurityCounts.exe','PODRECZNIK.txt',*changed_shared,MANIFEST,EXE):
            if new[n] == old[n]:
                continue
            require(fingerprint(target/n) == old[n])
            require(fingerprint(stage/n) == new[n])
            previous = stage/'previous'/n
            previous.parent.mkdir(parents=True,exist_ok=True)
            (target/n).rename(previous)
            replaced.append((n, previous))
            (stage/n).rename(target/n)
        package(target, incoming_pin, reader)
    except BaseException:
        for n, previous in reversed(replaced):
            if (target/n).exists():
                require(fingerprint(target/n) == new[n])
                (target/n).rename(stage/n)
            previous.rename(target/n)
        if replaced_engine is not None:
            if (target/dest).exists():
                (target/dest).rename(stage/source)
            replaced_engine.rename(target/dest)
        elif installed_engine:
            (target/dest).rename(stage/source)
        package(target, current_pin, reader, recover_local_arena=recover_local_arena)
        raise
    plan['applied'] = True
    try:
        shutil.rmtree(stage)
    except OSError:
        plan['locked_staging'] = str(stage)
    return plan


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    for name in ('target','incoming','backup'):
        args.add_argument('--'+name, type=Path, required=True)
    for name in ('current-pin','incoming-pin'):
        args.add_argument('--'+name, required=True)
    args.add_argument('--recover-local-arena', action='store_true', help='jawny odzysk zweryfikowanego lokalnego pakietu 16.0.8 z poprawką ARTEX; nie kwalifikuje starego źródła')
    args.add_argument('--apply', action='store_true', help='default is verification only')
    options = vars(args.parse_args())
    print(json.dumps(switch(reader=Path(r'C:\Program Files\MOON-LOS\SecurityCounts.exe'), **options)))
