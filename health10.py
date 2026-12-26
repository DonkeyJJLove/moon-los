"""MOON ŁOŚ – diagnostic projection. Source databases are read-only."""
from pathlib import Path
import sys,json,re,sqlite3,datetime as dt,statistics,collections,math
from contextlib import closing
if sys.flags.isolated:sys.path.insert(0,str(Path(__file__).resolve().parent))
ROOT=Path(__file__).resolve().parent
if ROOT.name in ("engine14","engine15","engine16","engine16.0.3","engine16.0.4","engine16.0.5","engine16.0.6","engine16.0.7","engine16.0.8","engine16.0.9","engine16.0.10","engine16.0.11","engine16.0.12","engine16.0.13"):ROOT=ROOT.parent
UTC=dt.timezone.utc
def ts(t):return dt.datetime.fromisoformat(t.replace('Z','+00:00')).timestamp()
def utc():return dt.datetime.now(UTC).isoformat(timespec='seconds')
def metrics(source,out,run,now):
    rows=source.execute("""select c.i,c.utc,c.channels,c.answer,c.host,a.decision,n.kind,b.rev,a.proposed
    from cycles c left join actions a using(i) left join notes n using(i) left join bindings b using(i)
    where c.answer is not null order by c.i""").fetchall()
    if not rows:raise ValueError('empty')
    records=[];channels=['System','Application','Defender','Security'];agents=['Bielik','GPT-OSS']
    summary=[];issues=[];missing=0;gaps=0;previous=None;bad=0;latency={m:[] for m in agents}
    def event(area,level,key,value):
        records.append((run,i+1,t,area,level,key,str(value)))
    for i,t,raw,answers,h,decision,note,rev,prop in rows:
        a=json.loads(answers);f=json.loads(raw);x=json.loads(h)
        if previous is not None:
            seconds=round(ts(t)-previous)
            if seconds>90 or seconds<=0:
                gaps+=1;event('Monitor','UWAGA','Odstęp między oknami',str(seconds)+' s')
        previous=ts(t)
        complete=[]
        for name,c in zip(channels,f):
            ok=c.get('ok') is True and not c.get('gap') and not c.get('more')
            complete.append(ok)
            if not ok:event(name,'LUKA','Brak pełnego odczytu',c.get('category') if c.get('category') in ('denied','not_found','read_error') else 'kolejka' if c.get('more') else 'niepełne')
        event('Monitor','OK' if all(complete) else 'LUKA','Okno','Pełne kanały %d/4  •  zdarzenia w odczytanych kanałach %d'%(sum(complete),sum(c.get('count',0) for c in f if c.get('ok'))))
        expected=3 if x.get('defender_1116') else 2 if x.get('critical') else 1 if x.get('errors') else -1 if x.get('gap') else 0
        good=[]
        for m in agents:
            item=a.get(m,{});v=item.get('host');ms=item.get('ms')
            valid=type(v)==int and v==expected;good.append(valid)
            if type(ms)==int and ms>=0:latency[m].append(ms)
            code=item.get('host_error',item.get('error','brak'))
            if code not in ('ValueError','TimeoutError','ConnectionRefusedError','model status','bad binding','schema','row_range'):code='brak poprawnej oceny'
            phase=item.get('host_phase',item.get('phase'))
            if phase in ('models endpoint','transport','status','binding','schema','row range','timeout'):code+=' • '+phase
            event(m,'OK' if valid else 'BŁĄD' if type(v)!=int else 'UWAGA','Ocena okna',('zgodna' if valid else code if type(v)!=int else 'rozbieżna')+'   •   '+(str(ms)+' ms' if type(ms)==int else 'brak czasu'))
        if not decision:missing+=1;event('Rejestr','LUKA','Brak decyzji','brak w danych historycznych')
        else:
            if rev is None:event('Rejestr','UWAGA','Wersja zasad nieustalona','Sprawdź pochodzenie decyzji • bez dopisywania wersji')
            checked=(decision=='ALLOW' and note==prop and note in ('review','summary')) or (decision=='HOLD' and note is None)
            bad+=int(not checked)
            event('Rejestr','OK' if checked else 'BŁĄD','Odczyt wpisu',decision+'   •   '+str(note or 'bez wpisu')+'   •   wersja '+str(rev or '—'))
        summary.append(complete+good)
    out.executemany("insert or ignore into readings values(?,?,?,?,?,?,?)",records)
    age=round(now-previous)
    from evidence import fresh
    status='BIEŻĄCE' if fresh(now-previous,now-previous,True) else 'NIEAKTUALNE'
    for k,n in enumerate(channels+agents):
        vals=[x[k] for x in summary];recent=vals[-20:]
        p=sorted(latency.get(n,[]));p95=str(p[math.ceil(.95*len(p))-1])+' ms' if p else '—'
        issues.append([n,('OK' if vals[-1] else 'LUKA' if k<4 else 'DO OCENY') if status=='BIEŻĄCE' else status,'%d / %d'%(sum(recent),len(recent)),'%d / %d'%(sum(vals),len(vals)),p95])
    notes=['Odstępy ponad 90 s lub nieprawidłowa kolejność czasu — %d. Zobacz wpisy Monitora.'%gaps,
        'Okna bez zapisanej decyzji — %d. Niespójne pary decyzja–wpis — %d.'%(missing,bad)]
    observer=f[0].get('observer',{})
    notes.append('Monitor ostatniego okna • '+str(observer.get('build') or 'wersja nieustalona')+' • '+str(observer.get('commit') or 'rewizja nieustalona'))
    for j,ch in enumerate(channels):
        if not summary[-1][j]:
            prior=next((k for k in range(len(summary)-1,-1,-1) if summary[k][j]),None)
            count=len(summary) if prior is None else len(summary)-prior-1
            prev='brak w próbie' if prior is None else 'okno '+str(rows[prior][0]+1)+' ('+rows[prior][1][:19].replace('T',' ')+' UTC)'
            fix='Sprawdź Security (UAC) w Centrum.' if j==3 else 'Sprawdź dostęp w Dziennikach Windows.'
            notes.insert(0,f'{ch} — kolejne niepełne odczyty: {count}. Ostatni pełny odczyt — {prev}. {fix}')
    for j,m in enumerate(agents,4):
        if not all(row[j] for row in summary[-20:]):notes.append(m+' — sprawdź brakujące lub rozbieżne oceny z ostatnich 20 okien.')
        elif not all(row[j] for row in summary):notes.append(m+' — w ostatnich 20 oknach brak powtórzeń wcześniejszych problemów z oceną.')
    return dict(last=i+1,age=age,status=status,summary=issues,notes=notes,run=run)
def shadow(records,calm):
    """Fixed-input replay. Start from known normal pace or a new session."""
    prior=None;quiet=changes=fast=n=0
    for r in records:
        if r.get('state') not in ('OK','kolejka','pierwsze 60 s') or r['prior'] not in (0,5,30):
            prior=None
            continue
        if not r['prior']:prior=0
        if prior is None:
            if r['prior']!=30:continue
            prior=30
        if prior!=5:quiet=0
        try:
            count=int(r['count'])
            if count<0 or not isinstance(r['ids'],dict):raise ValueError()
            urgent=r['state']=='kolejka' or any(k.endswith(('/1','/2')) for k in r['ids'])
        except (ValueError,TypeError,KeyError):
            prior=None
            continue
        quiet=0 if urgent or count>=3 else quiet+1
        pace=5 if not quiet or prior==5 and quiet<calm else 30
        changes+=prior>0 and prior!=pace
        fast+=pace==5
        prior=pace
        n+=1
    return n,changes,fast

def due_counts(slots):
    if slots is None:return None
    if any(x not in ('full','denied','partial','missed','paused','disabled') for x in slots):
        raise ValueError('schedule')
    active=[x for x in slots if x not in ('disabled','paused')]
    return active.count('full'),len(active),len(active)-active.count('missed')

def feeds(folder,run=None):
    from evidence import committed_rows
    events=collections.defaultdict(list);errors=0;bad=[0];seen={}
    files=sorted(folder.glob('feeds-????????.jsonl'))[-2:]
    for path in files:
        with path.open('rb') as f:
            if path.stat().st_size>4000000:f.seek(-4000000,2);f.readline()
            for d in committed_rows(f,bad,seen):
                try:
                    if run is not None and d.get('run')!=run:continue
                    key=d['name']
                    if type(key)!=str or type(d['pace'])!=int or type(d['prior'])!=int:raise ValueError()
                    ts(d['utc']);events[key].append(d)
                except (ValueError,TypeError,KeyError):errors+=1
    data=[]
    for name,g in events.items():
        g=g[-500:];last=g[-1];switch=sum(x['prior']>0 and x['prior']!=x['pace'] for x in g)
        failed=sum(x.get('state')=='brak' for x in g)
        data.append([name.replace('Microsoft-Windows-',''),len(g),switch,failed,str(last['pace'])+' s',last['utc'][:19].replace('T',' ')])
        if len(g)>=8:
            n,x,y=shadow(g,3)
            _,z,w=shadow(g,4)
            data[-1].append(f'{n} próbek • zmiany {x} → {z} • szybkie {y} → {w}' if n>=8 else 'Za mało danych')
    return sorted(data,key=lambda a:-a[2]),errors+bad[0]
def openlog(out):
    out.executescript('''create table if not exists readings(run text, i int,t text,area text,lvl text,kind text,detail text,primary key(run,i,area,kind));create index if not exists logtime on readings(t);''')
def evolution(db,now,versions=None):
    """Use actual timestamps. A missing model reply must not erase a channel sample."""
    start,end=db.execute('select start,deadline from config').fetchone()
    if end is not None and not end>start:raise ValueError('deadline')
    stop=now if end is None else min(now,end)
    names=('Bielik','GPT-OSS')
    keys=('System','Application','Defender','Security')
    data=[];breaks=[];last=None
    for i,t,c,h,l,a in db.execute('select i,utc,channels,host,lab,answer from cycles order by i'):
        when=ts(t)
        if last is not None and (when-last>90 or when<=last):
            breaks.append((i+1,round(when-last)))
        last=when
        x=json.loads(h);channels=json.loads(c);lab=json.loads(l)
        if len(channels)!=4:raise ValueError('channels')
        votes=json.loads(a or '{}') or {}
        ref=3 if x.get('defender_1116') else 2 if x.get('critical') else 1 if x.get('errors') else -1 if x.get('gap') else 0
        complete=tuple(s.get('ok') is True and s.get('gap') is False and s.get('more') is False for s in channels)
        values=[votes.get(m) or {} for m in names]
        verdicts=[v.get('host') if type(v.get('host')) is int and -1<=v['host']<=3 else None for v in values]
        data.append((when,complete,verdicts,ref,values,lab,channels,i+1))
    elapsed=max(0,stop-start)
    report=dict(progress=None if end is None else round(100*elapsed/(end-start),3),duration_mode='continuous' if end is None else 'bounded',expected=math.ceil(elapsed/60),
        actual=len(data),breaks=breaks,lost=sum(max(0,d-60) for _,d in breaks),
        latest=data[-1][-1] if data else 0,windows={})
    table=[];models=[]
    versions={} if versions is None else versions
    report["version_evidence_status"]=getattr(versions,"status","not_provided")
    # Absolute UTC clock hours, not a sliding sample count.
    boundary=math.floor(stop/3600)*3600
    periods=[(title,[r for r in data if minutes is None or stop-minutes*60<r[0]<=stop])
             for title,minutes in [('5 min',5),('15 min',15),('1 h',60),('6 h',360),('24 h',1440),('Cała próba',None)]]
    periods += [('Ostatnie 20 ocen',[r for r in data if any(v is not None for v in r[2])][-20:]),
                ('Ostatnia pełna godz. UTC',[r for r in data if boundary-3600<=r[0]<boundary]),
                ('Poprzednia pełna godz. UTC',[r for r in data if boundary-7200<=r[0]<boundary-3600])]
    segments=[];prior=None
    for r in data:
        delta=r[0]-prior[0] if prior else None
        cadence='start' if delta is None else 'przerwa/zegar' if delta<=0 or delta>90 or r[-1]!=prior[-1]+1 else 'szybki' if delta<50 else 'regularny'
        # ID absent is its own stratum, not identified by other windows.
        model=tuple((v.get('model') if isinstance(v.get('model'),str) else 'brak ID') for v in r[4])
        sec=r[6][3]
        access='pełny' if r[1][3] else 'odmowa' if sec.get('category')=='denied' else 'kolejka' if sec.get('more') else 'luka'
        # Keep valid/missing assessment segments separate as well as model identity.
        key=(versions.get(r[-1],{}).get('version'),model,access,cadence,tuple(v is not None for v in r[2]))
        if not segments or key!=segments[-1][0]:segments.append((key,[]))
        segments[-1][1].append(r);prior=r
    report['segments']=[]
    for key,rows in segments:
        version,ids,access,cadence,valid=key
        title=f"#{rows[0][-1]}–{rows[-1][-1]} | proj. {version if version is not None else 'nieustalona'} | {access} | {cadence} | oceny {int(valid[0])}/{int(valid[1])}"
        report['segments'].append(dict(title=title,first=rows[0][-1],last=rows[-1][-1],start=rows[0][0],end=rows[-1][0],version=version,model_ids=ids,access=access,cadence=cadence,valid=valid,n=len(rows)))
        periods.append((title,rows))
    def ratio(a,b):return f'{a}/{b}' if b else '—'
    for title,rows in periods:
        n=len(rows)
        full=pair=both=agreement=gapmatch=positive=0
        by={};coverage={}
        for _,ok,v,ref,_,_,_,_ in rows:
            full+=all(ok)
            pair+=None not in v
            agreement+=None not in v and v[0]==v[1]
            both+=all(ok) and v[0]==v[1]==ref
            gapmatch+=not all(ok) and v[0]==v[1]==ref==-1
            positive+=ref>0
        for j,key in enumerate(keys):
            coverage[key]=[sum(r[1][j] for r in rows),sum(r[6][j]['count'] for r in rows if r[6][j].get('ok'))]
        for j,m in enumerate(names):
            p=sorted(r[4][j]['ms'] for r in rows if type(r[4][j].get('ms')) is int and r[4][j]['ms']>=0)
            q=[p[math.ceil(k*len(p)/100)-1] if p else None for k in (50,95,99)]
            answered=sum(r[2][j]!=None for r in rows)
            match=sum(r[2][j]==r[3] for r in rows)
            lab_ok=sum(type(r[4][j].get('lab')) is int and r[4][j]['lab']==r[5].get('row') for r in rows)
            by[m]=dict(answered=answered,match=match,lab=lab_ok,timed=len(p),ms=q)
            models.append([title,m+(' | '+str(rows[0][4][j].get('model') or 'brak ID') if title.startswith('#') and rows else ''),ratio(answered,n),ratio(match,n),ratio(lab_ok,n),str(len(p))]+[str(v) if v is not None else '—' for v in q])
        report['windows'][title]=dict(n=n,coverage=coverage,full=full,pair=pair,agree=agreement,
            verified=sum(None not in r[2] and all(x.get('model')==name for x,name in zip(r[4],('bielik-research-q8','gpt-oss-20b-MXFP4.gguf'))) for r in rows),
            complete_match=both,gap_match=gapmatch,positive=positive,models=by)
        table.append([title,str(n),ratio(full,n),ratio(pair,n),ratio(agreement,pair),ratio(both,full),str(gapmatch),str(positive)])
    return report,table,models

def record(db,run,report):
    # Persist compact summaries; per-segment detail is replayable, not copied per refresh.
    db.execute('create table if not exists evolution(run text,window_id int,version int,utc text,metrics text,primary key(run,window_id,version))')
    db.execute('insert or ignore into evolution values(?,?,?,?,?)',(run,report['latest'],16,utc(),json.dumps(dict(report,windows={k:v for k,v in report['windows'].items() if not k.startswith('#')},segments=len(report.get('segments',[]))),ensure_ascii=False)))
    db.execute('delete from evolution where rowid in (select rowid from evolution order by rowid desc limit -1 offset 10000)')


def progress_line(report):
    """Render trial duration without treating an unbounded run as a percentage."""
    if report.get('duration_mode')=='continuous':
        duration='Czas próby: ciągła, bez terminu końcowego'
    else:
        progress=report.get('progress')
        if type(progress) in (int,float) and math.isfinite(progress):
            duration=f'Czas próby {progress:.2f}%'
        else:
            duration='Czas próby: brak wiarygodnego postępu'
    return (f"{duration}   •   okna {report['actual']} / ~{report['expected']} przy 60 s"
            f"   •   przerwy {len(report['breaks'])}   •   szacowana strata {report['lost']} s")

def run(root):
    from scope3 import scope_target
    folder=root/'runs'
    path=scope_target(folder,None,False)
    name=path.parent.name
    logs=root/'diagnostics';logs.mkdir(exist_ok=True)
    with closing(sqlite3.connect(logs/'health.sqlite')) as out:
        openlog(out)
        with out,closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
            db.execute('BEGIN')
            now=dt.datetime.now(UTC).timestamp()
            result=metrics(db,out,name,now)
            if db.execute("select 1 from sqlite_master where name='config'").fetchone():
                if sys.flags.isolated:sys.path.insert(0,str(Path(__file__).resolve().parent))
                from alarm12 import observer_versions
                versions=observer_versions(root,name)
                report,result['periods'],result['timings']=evolution(db,now,versions)
                if versions.status!="ok":result['notes'].append(versions.source_for(0))
                result['progress']=progress_line(report)
                if '--check' not in sys.argv and report['latest']==result['last']:record(out,name,report)
            out.execute("delete from readings where rowid in (select rowid from readings order by t desc,rowid desc limit -1 offset 50000)")
        result['events']=out.execute("select t,i,area,lvl,kind,detail from readings where run=? order by t desc,rowid desc limit 3000",(name,)).fetchall()
    try:
        info=json.loads((folder/name/'report.json').read_text(encoding="utf-8-sig"))
        from evidence import fresh
        age=now-ts(info['updated'])
        stopped=(root/'STOP').exists() or info.get('status')=='stopped'
        good=fresh(result['age'],age,not stopped and info.get('status')=='running' and '--active' in sys.argv)
        result['status']='WSTRZYMANO' if stopped else 'BIEŻĄCE' if good else 'NIEAKTUALNE'
        result['notes'].append('Wiek raportu '+str(int(age))+' s. Wiek pomiaru '+str(result['age'])+' s.')
    except (ValueError,TypeError,KeyError,OSError):
        result['status']='BRAK RAPORTU'
    if result['status']!='BIEŻĄCE':
        for item in result['summary']:item[1]=result['status']
    result['feeds'],errors=feeds(root/'model-local',name)
    result['notes'].append('Źródła dodatkowe tej próby • ostatnie 500 zapisów na źródło, w tym rozgrzewka. Brak historii harmonogramu.')
    if errors:result['notes'].append('Nieczytelne rekordy źródeł dodatkowych — '+str(errors))
    for f in result['feeds']:
        if f[2]>=8 and f[2]>=.2*f[1]:result['notes'].append(f[0]+' — częste zmiany tempa. Sprawdź próg w Adaptacji i udział własnych pomiarów.')
    return result
if __name__=='__main__':print(json.dumps(run(ROOT),ensure_ascii=True))
