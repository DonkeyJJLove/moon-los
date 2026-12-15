"""Read-only local evidence for MOON LOS. No event descriptions."""
import json,sys,sqlite3,re
from pathlib import Path
from contextlib import closing
ROOT=Path(__file__).resolve().parent
if ROOT.name in ("engine14","engine15"):ROOT=ROOT.parent
def read(db,n):
    if n not in (15,60,120,360,1440,4320):raise ValueError('limit')
    rows=db.execute("""SELECT c.i,c.utc,c.channels,c.host,c.answer,c.lab,a.decision,a.proposed,n.kind,a.cycle_hash,n.digest,a.agent,a.checked_by,b.rev
    FROM cycles c LEFT JOIN actions a USING(i) LEFT JOIN notes n USING(i) LEFT JOIN bindings b USING(i)
    WHERE c.answer IS NOT NULL ORDER BY c.i DESC LIMIT ?""",(n,)).fetchall()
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
    enrich(result,ROOT/'model-local')
    return result

def enrich(result,folder):
    import datetime as dt
    from bisect import bisect_right
    data={}
    def ts(x):return dt.datetime.fromisoformat(x.replace('Z','+00:00')).timestamp()
    for file in sorted(folder.glob('feeds-????????.jsonl'))[-5:]:
        with file.open(encoding='utf-8-sig') as f:
            for line in f:
                try:
                    d=json.loads(line); t=ts(d['utc']);k=d['name']
                    data.setdefault(k,[]).append((t,d['state'],d['count'],d['pace'],d['reason']))
                except (KeyError,ValueError,TypeError):continue
    for row in result:row.append({})
    for k,items in data.items():
        items.sort();times=[x[0] for x in items]
        for row in result:
            now=ts(row[1]);idx=bisect_right(times,now)-1
            if idx<0:continue
            t,state,n,pace,reason=items[idx]
            if now-t<=min(90,pace+5):row[-1][k]=[int(n) if state=='OK' else None,round(now-t),pace,reason]

if __name__=='__main__':
    folder=ROOT/'runs'
    name=(folder/'last.txt').read_text().strip()
    if not re.fullmatch('[0-9]{8}T[0-9]{12}Z',name):raise ValueError('run')
    with closing(sqlite3.connect((folder/name/'data.sqlite').as_uri()+'?mode=ro',uri=True)) as db:
        db.execute('BEGIN')
        print(json.dumps(read(db,int(sys.argv[1])),separators=(',',':'),ensure_ascii=True))
