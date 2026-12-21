"""Read-only verification of the private, fresh Windows DEV build. No activation."""
from hashlib import sha256
from pathlib import Path
import json
import re
import argparse
import sqlite3
from contextlib import closing
import subprocess

ENGINE={'semantics.py','monitor3.py','evidence.py','scope3.py','advice3.py','gate3.py','alarm12.py','health10.py','observe5.py','window_analysis.py','layer_evidence.py','hypotheses_v2.py','window_analysis.schema.json'}
ENGINE.update({'causal21.py','causal_integrity21.py','causal_plan21.py','causal_adapter21.py','causal_report21.py','causal_source21.py','causal_producer21.py','causal_journal21.py','causal_reader21.py','causal_config21.py'})
ENGINE.update({'causal22_candidate.py','causal22_marker.py','causal22_recovery.py','causal22_report.py','causal22_twopass.py'})
ENGINE.update({'reconstruction27.py','reconstruction_report27.py'})
ENGINE.update({'evidence_graph_fix.py','observation_time_fix.py'})
ASSETS={'Los.ico','PODRECZNIK.txt','events.ps1'}
EXPERIMENT={'arena_'+name+'.py' for name in ('pair','host','web','view','watch','observer','trial')}


def require(value):
    if not value:raise ValueError('incompatible package or inconsistent provenance')


def fingerprint(path):
    require(path.is_file() and path.resolve(strict=True)==path.absolute())
    return sha256(path.read_bytes()).hexdigest().upper()


def rollback_allowed(target_major,case_versions):
    """Only describes compatibility of the case journal. Never changes data."""
    if type(target_major) is not int or target_major not in (15,16):return False
    return all(type(ver) is int and (ver==0 or (ver==1 and target_major==16))
               for ver in case_versions)


def closed_history_id(path):
    """Fingerprint a quiescent, isolated test history. Never ignore a live WAL."""
    require(path.is_file() and path.resolve(strict=True)==path)
    def busy():
        return any(f.is_symlink() or f.exists() for f in
                   (path.with_name(path.name+ext) for ext in ('-wal','-shm','-journal')))
    if busy():return None
    h=sha256()
    stat=path.stat()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    now=path.stat()
    key=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
    if busy() or key(stat)!=key(now):return None
    return key(now),h.digest()


def rollback_barriers(folder,target_major):
    """Report known hard incompatibilities. An empty list cannot authorize a switch."""
    require(type(target_major) is int and target_major in (15,16))
    root=folder.resolve(strict=True)
    require(root.is_dir())
    failures=set()
    def safe(p):
        require(p.resolve(strict=True)==p)
        return p
    if not (root/'runs').is_dir():failures.add('no-history')
    for child in ('diagnostics','runs','diagnostics/cases','diagnostics/references'):
        d=root/child
        if d.exists() or d.is_symlink():require(safe(d).is_dir())
    for name in ('cases','references'):
        for file in (root/'diagnostics'/name).rglob('*'):
            if safe(file).is_dir():continue
            if file.suffix!='.json':
                failures.add('unverified-file')
                continue
            row=json.loads(file.read_text('utf-8-sig'))
            require(type(row) is dict)
            ver=row.get('schema',0)
            if name=='cases':
                if not rollback_allowed(target_major,[ver]):failures.add('case-schema')
            elif target_major==15 or type(ver) is not int or ver!=1:failures.add('references')
    inspected=0
    for run in (root/'runs').glob('*'):
        if not safe(run).is_dir():continue
        database=safe(run/'data.sqlite')
        before=closed_history_id(database)
        if before is None:
            failures.add('busy-history')
            continue
        # ONLY for an offline, closed copy. The normal live reader must see WAL changes.
        with closing(sqlite3.connect(database.as_uri()+'?mode=ro&immutable=1',uri=True,timeout=1)) as db:
            db.execute('pragma query_only=ON')
            db.execute('begin')
            tables={r[0] for r in db.execute("select name from sqlite_master where type='table'")}
            if 'cycles' not in tables or db.execute('pragma user_version').fetchone()[0]!=0:
                failures.add('unknown-database')
            if target_major==15 and 'usage_v1' in tables:failures.add('usage')
            db.rollback()
        if before!=closed_history_id(database):failures.add('changed-history')
        inspected+=1
    if not inspected and 'busy-history' not in failures:failures.add('no-history')
    return sorted(failures)


def verify_reader(dest,meta,installed_reader):
    require(fingerprint(dest/'SecurityCounts.exe')==meta['reader_binary_sha256'])
    if installed_reader is None:
        require(meta['reader_mode']=='new-reader' and meta['reader_sha256']==meta['reader_binary_sha256'])
    else:
        require(meta['reader_mode']=='retain-installed' and installed_reader.resolve()!=
                (dest/'SecurityCounts.exe').resolve() and fingerprint(installed_reader)==meta['reader_sha256'])
    expected='static class ReaderPin { public const string Sha256="'+meta['reader_sha256']+'"; }'
    require(fingerprint(dest/'ReaderPin.cs')==sha256(expected.encode('ascii')).hexdigest().upper())


def verify(root,source_head,*,installed_reader=None,location=None):
    dest=root/'dist' if location is None else location
    require(dest.absolute()==dest.resolve(strict=True))
    path=dest/'build-manifest.json'
    manifest_sha=fingerprint(path)
    meta=json.loads(path.read_text(encoding='utf-8-sig'))
    require(meta['schema']==2 and meta['dirty'] is False
            and meta['source_commit']==source_head and re.fullmatch('[a-f0-9]{40}',source_head))
    require(meta['ui_version']=='16.0.12.0' and meta['release']==16)
    require(fingerprint(dest/'MOON-LOS.exe')==meta['exe_sha256'])
    verify_reader(dest,meta,installed_reader)
    require(fingerprint(dest/'PODRECZNIK.txt')==meta['manual_sha256'])
    pins=dict(re.findall(r'\{"([^"]+)","([a-f0-9]{64})"\}',(root/'Pins3.cs').read_text(encoding='utf8')))
    require(set(pins)==ENGINE|{'events.ps1','Los.ico'})
    versioned='engine'+meta['ui_version'].rsplit('.',1)[0]
    require((dest/versioned).is_dir())
    selected=versioned
    for field,directory,names in [('engine',selected,ENGINE),('assets','',ASSETS),('arena','arena152',EXPERIMENT)]:
        require(set(meta[field])==names)
        if directory:require({p.name for p in (dest/directory).iterdir()}==names)
        for name in names:
            value=fingerprint(dest/directory/name)
            require(value==meta[field][name]==fingerprint(root/name))
            if name in pins:require(pins[name].upper()==value)
    require(manifest_sha==fingerprint(path))
    return dict(engine_folder=selected,validation='package-only',source=source_head,ui=meta['ui_version'],
                sha256=meta['exe_sha256'],manifest=manifest_sha,reader=meta['reader_binary_sha256'],
                mode=meta['reader_mode'],pinned_reader=meta['reader_sha256'],engine=len(ENGINE),assets=len(ASSETS),separate=len(EXPERIMENT),pins=len(pins))


def main():
    root=Path(__file__).resolve().parent
    def git(*args):
        return subprocess.check_output(['git',*args],cwd=root,text=True).strip()
    head=git('rev-parse','HEAD')
    require(not git('status','--porcelain=v1','--untracked-files=all'))
    parser=argparse.ArgumentParser()
    parser.add_argument('--retained',action='store_true',help='validate the Windows installed-reader pin')
    parser.add_argument('--check-return-to-15',metavar='ISOLATED_HISTORY',type=Path)
    parser.add_argument('--installed',type=Path,help='verify an existing installation without touching history')
    args=parser.parse_args()
    retained=Path(r'C:\Program Files\MOON-LOS\SecurityCounts.exe') if args.retained else None
    result=verify(root,head,installed_reader=retained,location=args.installed)
    if args.check_return_to_15:
        barriers=rollback_barriers(args.check_return_to_15,15)
        result['known_barriers']=barriers
        if barriers:raise SystemExit('HOLD: '+','.join(barriers))
    require(head==git('rev-parse','HEAD') and not git('status','--porcelain=v1','--untracked-files=all'))
    print(json.dumps(result,sort_keys=True))

if __name__=='__main__':main()
