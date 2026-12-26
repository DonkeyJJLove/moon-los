"""Read-only local evidence for MOON LOS. No event descriptions."""
import json,sys,sqlite3,re
from pathlib import Path
from contextlib import closing
ROOT=Path(__file__).resolve().parent
if ROOT.name in ("engine14","engine15","engine16","engine16.0.3","engine16.0.4","engine16.0.5","engine16.0.6","engine16.0.7","engine16.0.8","engine16.0.9","engine16.0.10","engine16.0.11","engine16.0.12","engine16.0.13"):ROOT=ROOT.parent
if sys.flags.isolated:sys.path.insert(0,str(Path(__file__).resolve().parent))
from evidence import interval,committed_rows,consecutive,uint

def read(db,n,prefix=0,run=None,shadow=False,folder=None):
    if type(prefix)!=int or not 0<=prefix<=4641:raise ValueError('prefix')
    if n not in (15,60,120,360,1440,4320):raise ValueError('limit')
    rows=db.execute("""SELECT c.i,c.utc,c.channels,c.host,c.answer,c.lab,a.decision,a.proposed,n.kind,a.cycle_hash,n.digest,a.agent,a.checked_by,b.rev
    FROM cycles c LEFT JOIN actions a USING(i) LEFT JOIN notes n USING(i) LEFT JOIN bindings b USING(i)
    WHERE c.answer IS NOT NULL ORDER BY c.i DESC LIMIT ?""",(n+prefix,)).fetchall()
    result=[]
    import hashlib
    for i,t,raw,x,r,l,decision,prop,note,digest,nd,agent,check,rev in reversed(rows):
        channels=json.loads(raw);ans=json.loads(r)
        if len(channels)!=4:raise ValueError()
        feeds=[]
        for c in channels:
            ok=c.get('ok') is True
            state=(c.get('category') or 'brak') if not ok else 'kolejka' if c.get('more') else 'luka' if c.get('gap') else 'OK'
            feeds.append([state,c.get('count') if ok else None,c.get('groups',{}) if ok else {},c.get('source','Windows'),c.get('root','')])
        def flag(k,keys):
            v=[channels[0].get(k,{}).get(x) for x in keys]
            return 0 if False in v else 1 if all(x is True for x in v) else -1
        fw=flag('profiles',['Domain','Private','Public'])
        av=flag('protection',['Service','Antivirus','Realtime','Signatures','EventLog'])
        models=[]
        for m,expected in [('Bielik','bielik-research-q8'),('GPT-OSS','gpt-oss-20b-MXFP4.gguf')]:
            a=ans.get(m,{})
            models.append([a.get('host') if type(a.get('host'))==int and -1<=a['host']<=3 else None,-1 if not a.get('model') else int(a['model']==expected),a.get('ms'),a.get('lab') if type(a.get('lab')) is int else None,a.get('model','—')])
        binding=hashlib.sha256(json.dumps((t,raw,x,r)).encode()).hexdigest()
        ledger=-1 if not decision or rev is None else int(digest==binding and ((decision=='HOLD' and note is None) or (decision=='ALLOW' and note==prop and nd==digest and prop in ('summary','review'))))
        result.append([i+1,t,feeds,models,fw,av,ledger,decision or '—',prop or '—',note or '—',agent or '—',check or '—',rev,json.loads(l)['row']])
    replay={}
    if shadow:
        from alarm12 import shadow_replay
        replay=shadow_replay(db)
    enrich(result,folder or ROOT/'model-local',run,replay)
    return result

def enrich(result,folder,run=None,replay=None):
    import datetime as dt
    from bisect import bisect_right
    data={};seen={}
    def ts(x):return dt.datetime.fromisoformat(x.replace('Z','+00:00')).timestamp()
    for file in sorted(folder.glob('feeds-????????.jsonl'))[-5:]:
        with file.open(encoding='utf-8-sig') as f:
            for d in committed_rows(f,seen=seen):
                try:
                    t=ts(d['utc']);k=d['name']
                    if run and d.get('run',run)!=run:continue
                    d['utc']=t
                    if 'available' in d:d['available']=ts(d['available'])
                    try:d['from']=ts(d['from'])
                    except (KeyError,ValueError,TypeError,AttributeError,OSError):d['from']=None
                    if not uint(d.get('pace')):
                        d.update(state='brak',pace=1,reason='nieprawidłowy odstęp')
                    if d.get('state')=='OK' and uint(d.get('count')) is None:
                        d.update(state='brak',reason='nieprawidłowy licznik')
                    if not d.get('state'):d['state']='brak'
                    data.setdefault(k,[]).append(d)
                except (KeyError,ValueError,TypeError,AttributeError,OSError):continue
    stamps=[ts(row[1]) for row in result]
    for row in result:
        row.extend([{}, {}, replay[row[0]] if replay else {}])
    for k,items in data.items():
        items.sort(key=lambda d:d['utc']);times=[x['utc'] for x in items]
        for j,row in enumerate(result):
            now=stamps[j];end=bisect_right(times,now)
            idx=end-1
            while idx>=0 and items[idx].get('available',times[idx])>now:idx-=1
            if idx<0:continue
            d=items[idx];pace=int(d['pace'])
            if now-times[idx]<=min(90,pace+5):
                row[14][k]=[int(d['count']) if d['state']=='OK' else None,round(now-times[idx]),pace,d.get('reason','')+('' if d.get('confirmed') else ' • rekonstrukcja bez potwierdzenia czasu'),bool(run and d.get('run')==run and d.get('confirmed') is True)]
            if not j or not consecutive((result[j-1][0],stamps[j-1]),(row[0],now)):continue
            left=stamps[j-1]
            part=interval(items[bisect_right(times,left):end],left,now,run)
            if part['quality']!='brak':row[15][k]=part

if __name__=='__main__':
    from scope3 import scope_target
    folder=ROOT/'runs'
    path=scope_target(folder,None,False)
    name=path.parent.name
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
        db.execute('BEGIN')
        n=int(sys.argv[1]);prefix=int(sys.argv[2]) if len(sys.argv)>2 else 0
        data=read(db,n,prefix,name)
        db.rollback()
        result=dict(run=name,hidden=data[:-n],rows=data[-n:]) if len(sys.argv)>2 else data
        print(json.dumps(result,separators=(',',':'),ensure_ascii=True))
