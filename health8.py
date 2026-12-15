"""MOON ŁOŚ – diagnostic projection. Source databases are read-only."""
from pathlib import Path
import sys,json,re,sqlite3,datetime as dt,statistics,collections,math
from contextlib import closing
ROOT=Path(__file__).resolve().parent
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
            event(m,'OK' if valid else 'BŁĄD' if type(v)!=int else 'UWAGA','Ocena okna',('zgodna' if valid else code if type(v)!=int else 'rozbieżna')+'   •   '+(str(ms)+' ms' if type(ms)==int else 'brak czasu'))
        if not decision:missing+=1;event('Rejestr','LUKA','Brak decyzji','brak w danych historycznych')
        else:
            checked=(decision=='ALLOW' and note==prop and note in ('review','summary')) or (decision=='HOLD' and note is None)
            bad+=int(not checked)
            event('Rejestr','OK' if checked else 'BŁĄD','Odczyt wpisu',decision+'   •   '+str(note or 'bez wpisu')+'   •   wersja '+str(rev or '—'))
        summary.append(complete+good)
    out.executemany("insert or ignore into readings values(?,?,?,?,?,?,?)",records)
    age=round(now-previous)
    status='BIEŻĄCE' if 0<=age<=125 else 'NIEAKTUALNE'
    for k,n in enumerate(channels+agents):
        vals=[x[k] for x in summary];recent=vals[-20:]
        p=sorted(latency.get(n,[]));p95=str(p[math.ceil(.95*len(p))-1])+' ms' if p else '—'
        issues.append([n,('OK' if vals[-1] else 'LUKA' if k<4 else 'DO OCENY') if status=='BIEŻĄCE' else status,'%d / %d'%(sum(recent),len(recent)),'%d / %d'%(sum(vals),len(vals)),p95])
    notes=['Odstępy ponad 90 s lub nieprawidłowa kolejność czasu — %d. Zobacz wpisy Monitora.'%gaps,
        'Okna bez zapisanej decyzji — %d. Niespójne pary decyzja–wpis — %d.'%(missing,bad)]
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
def feeds(folder):
    events=collections.defaultdict(list);errors=0
    files=sorted(folder.glob('feeds-????????.jsonl'))[-2:]
    for path in files:
        with path.open('rb') as f:
            if path.stat().st_size>4000000:f.seek(-4000000,2);f.readline()
            for line in f:
                try:
                    d=json.loads(line.decode('utf-8-sig'));key=d['name']
                    if type(key)!=str or type(d['pace'])!=int or type(d['prior'])!=int:raise ValueError()
                    ts(d['utc']);events[key].append(d)
                except (ValueError,TypeError,KeyError):errors+=1
    data=[]
    for name,g in events.items():
        g=g[-500:];last=g[-1];switch=sum(x['prior']>0 and x['prior']!=x['pace'] for x in g)
        failed=sum(x.get('state')=='brak' for x in g)
        data.append([name.replace('Microsoft-Windows-',''),len(g),switch,failed,str(last['pace'])+' s',last['utc'][:19].replace('T',' ')])
    return sorted(data,key=lambda a:-a[2]),errors
def openlog(out):
    out.executescript('''create table if not exists readings(run text, i int,t text,area text,lvl text,kind text,detail text,primary key(run,i,area,kind));create index if not exists logtime on readings(t);''')
def run(root):
    folder=root/'runs';name=(folder/'last.txt').read_text().strip()
    if not re.fullmatch('[0-9]{8}T[0-9]{12}Z',name):raise ValueError('run')
    logs=root/'diagnostics';logs.mkdir(exist_ok=True)
    with closing(sqlite3.connect(logs/'health.sqlite')) as out:
        openlog(out)
        with out,closing(sqlite3.connect((folder/name/'data.sqlite').as_uri()+'?mode=ro',uri=True)) as db:
            db.execute('BEGIN')
            result=metrics(db,out,name,dt.datetime.now(UTC).timestamp())
            out.execute("delete from readings where rowid in (select rowid from readings order by t desc,rowid desc limit -1 offset 50000)")
        result['events']=out.execute("select t,i,area,lvl,kind,detail from readings where run=? order by t desc,rowid desc limit 3000",(name,)).fetchall()
    result['feeds'],errors=feeds(root/'model-local')
    if errors:result['notes'].append('Nieczytelne rekordy źródeł dodatkowych — '+str(errors))
    for f in result['feeds']:
        if f[2]>=8 and f[2]>=.2*f[1]:result['notes'].append(f[0]+' — częste zmiany tempa. Sprawdź próg w Adaptacji i udział własnych pomiarów.')
    return result
if __name__=='__main__':print(json.dumps(run(ROOT),ensure_ascii=True))
