import sqlite3,json,sys,time,os,re
from pathlib import Path
from contextlib import closing
MODELS={'Bielik':'bielik-research-q8','GPT-OSS':'gpt-oss-20b-MXFP4.gguf'}
def prepare(db):
    db.executescript("""CREATE TABLE IF NOT EXISTS policies(rev INTEGER PRIMARY KEY,mask INTEGER NOT NULL CHECK(mask BETWEEN 0 AND 31),utc TEXT DEFAULT CURRENT_TIMESTAMP,who TEXT,kind TEXT);
    INSERT OR IGNORE INTO policies(rev,mask,who,kind) VALUES(1,31,'MOON','start');
    CREATE TABLE IF NOT EXISTS bindings(i INTEGER PRIMARY KEY,rev INTEGER NOT NULL);""")
def active(db):
    return db.execute('SELECT rev,mask FROM policies ORDER BY rev DESC LIMIT 1').fetchone()
def restrict(mask,agent,kind,gap,answers):
    if any(answers.get(a,{}).get('model')!=v for a,v in MODELS.items()):return 'Brak zgodności identyfikatora modelu'
    if agent not in MODELS or kind not in ('review','summary') or type(mask)!=int or not 0<=mask<=31:return 'Poza zakresem'
    bit=(2 if agent=='GPT-OSS' else 0)+int(kind=='summary')
    if not mask&(1<<bit):return 'Zapis wyłączony przez operatora'
    if gap and (kind=='summary' or not mask&16):return 'Luka odczytu'
    return ''
def deploy(db,rev,mask,rollback=False,current=None):
    with db:
        db.execute('BEGIN IMMEDIATE')
        if current is not None and not current():raise ValueError('trial changed')
        if active(db)[0]!=rev:raise ValueError('stale')
        if rollback:mask=db.execute('SELECT mask FROM policies WHERE rev=?',(rev-1,)).fetchone()[0]
        if type(mask)!=int or not 0<=mask<=31:raise ValueError('mask')
        db.execute('insert into policies(mask,who,kind) values(?,?,?)',(mask,os.getlogin(),'cofnięcie' if rollback else 'wdrożenie'))
        if active(db)!=(rev+1,mask):raise ValueError('readback')
        if current is not None and not current():raise ValueError('trial changed')
def preview(db,mask):
    import gate3, monitor3
    with closing(sqlite3.connect(':memory:')) as scratch:
        monitor3.init(scratch);gate3.prepare(scratch)
        scratch.execute('update policies set mask=?',(mask,));scratch.commit()
        for row in reversed(db.execute("select * from cycles where answer is not null order by i desc limit 120").fetchall()):
            with scratch:scratch.execute('insert into cycles values(?,?,?,?,?,?)',row)
            gate3.check(scratch,row[0],gate3.identity(scratch,row[0]))
        return dict(scratch.execute('select decision,count(*) from actions group by decision'))
def view(db,limit=120):
    rev,mask=active(db)
    if limit not in (15,60,120,360,1440,4320):raise ValueError()
    rows=db.execute('select i,utc,channels,host,lab,answer from cycles where answer is not null order by i desc limit ?',(limit,)).fetchall()
    series=[];details={};freq={};models=[];scopes={}
    for m in MODELS:scopes[m]=[0,0,0,0,0,0]

    scores=[0]*6
    trace=[]
    label={None:'brak',-1:'luka',0:'bez wskazań',1:'błąd',2:'krytyczne',3:'Defender'}
    import monitor3
    for i,utc,c,h,l,a in rows:
        channels=json.loads(c);x=monitor3.signals(channels);ans=json.loads(a);ref=monitor3.priority(x)
        votes=[v if monitor3.valid_vote(v) else None for v in (ans.get(m,{}).get('host') for m in MODELS)]
        checks=[not x['gap'],all(ans.get(m,{}).get('model')==v for m,v in MODELS.items()),all(type(v)==int and v==ref for v in votes),all(type(ans.get(m,{}).get('lab')) is int and ans.get(m,{}).get('lab')==json.loads(l)['row'] for m in MODELS),all(v is True for v in [channels[0].get('profiles',{}).get(k) for k in ('Domain','Private','Public')]),all(channels[0].get('protection',{}).get(k) is True for k in ('Service','Antivirus','Realtime','Signatures','EventLog'))]
        scores=[v+int(b) for v,b in zip(scores,checks)]
        elapsed={m:t for m in MODELS if type(t:=ans.get(m,{}).get('ms')) is int and 0<=t<=2147483647}
        series.append([i+1,utc,sum(t['count'] for t in channels),sum(t['ok'] and not t['gap'] and not t['more'] for t in channels),sum(type(v)==int and v==ref for v in votes),max(elapsed.values()) if len(elapsed)==len(MODELS) else None,x['errors']+x['critical'],x['defender_1116']])
        for m in MODELS:
            r=ans.get(m,{})
            for j,b in enumerate([monitor3.valid_vote(r.get('host')),monitor3.valid_vote(r.get('host')) and r['host']==ref,type(r.get('lab')) is int and r.get('lab')==json.loads(l)['row'],r.get('model')==MODELS[m],elapsed.get(m,0),m in elapsed]):scopes[m][j]+=int(b)
        desc=[utc+'   /   '+json.loads(l)['name']]
        for name,t in zip(monitor3.NAMES,channels):
            desc.append(name+'   '+str(t.get('root') or ('luka' if t['gap'] or t['more'] else t['count']))+'   '+', '.join(k+' × '+str(v) for k,v in list(t['groups'].items())[:12]))
            for k,v in t['groups'].items():
                key=(name,k)
                if key not in freq:freq[key]=[0,0,i+1]
                freq[key][0]+=v;freq[key][1]+=1
        for m in MODELS:
            r=ans.get(m,{})
            desc.append(m+'   '+str(r.get('model','bez ID'))+'   '+str(elapsed.get(m,'—'))+' ms   '+str(r.get('host_error',r.get('error','')))+'   '+str(r.get('host_phase',r.get('phase',''))))
        details[str(i+1)]='\r\n'.join(desc)
        if True:
            trace.append([i+1,utc[11:19],label[ref]]+[label.get(v,'?') for v in votes]+['tak' if checks[3] else 'brak zgodności',channels[3].get('category','luka' if channels[3]['gap'] or channels[3]['more'] else 'OK')])
    acts=db.execute("""select a.i+1,a.agent,a.checked_by,a.proposed,a.decision,coalesce(b.rev,'nieustalona • kontrola'),coalesce(n.kind,'—'),a.why from actions a left join bindings b using(i) left join notes n using(i) order by a.i desc limit ?""",(limit,)).fetchall()
    logs=db.execute("select rev,utc,who,kind,mask from policies order by rev desc limit 30").fetchall()
    inv=[[n,v,len(rows)-v,'stałe w próbie' if rows and v==len(rows) else 'do oceny'] for n,v in zip(['Ciągły odczyt 4 kanałów','Oba identyfikatory potwierdzone','Dwie oceny zgodne z regułą','Dwie poprawne próby kontrolne','Trzy profile zapory aktywne','Pięć wskaźników ochrony'],scores)]
    for m,vals in scopes.items(): models.append([m,len(rows)]+vals[:4]+[round(vals[4]/vals[5]) if vals[5] else '—',vals[5]])
    patterns=[[name,k]+v for (name,k),v in sorted(freq.items(),key=lambda z:-z[1][0])[:200]]
    return dict(series=series[::-1],models=models,patterns=patterns,details=details,rev=rev,mask=mask,trace=trace,acts=acts,logs=logs,inv=inv)
def scope_target(folder,expected,write):
    root=folder.resolve(strict=True)
    pointer=(root/'last.txt').resolve(strict=True)
    if root!=folder.absolute() or pointer!=root/'last.txt':raise ValueError('pointer')
    name=pointer.read_text().strip()
    if not re.fullmatch(r'[0-9]{8}T[0-9]{12}Z',name):raise ValueError('run')
    if (write or expected is not None) and name!=expected:raise ValueError('trial changed')
    path=(root/name/'data.sqlite').resolve(strict=True)
    if path.parent.parent!=root or path.parent.name!=name or path.name!='data.sqlite':raise ValueError('scope')
    if (root/name/'report.json').resolve()!=root/name/'report.json':raise ValueError('report')
    return path

if __name__=='__main__':
    root=Path(__file__).resolve().parent
    sys.path.insert(0,str(root))
    if root.name in ("engine14","engine15","engine16","engine16.0.3","engine16.0.4","engine16.0.5","engine16.0.6","engine16.0.7","engine16.0.8","engine16.0.9","engine16.0.10","engine16.0.11","engine16.0.12","engine16.0.13"):root=root.parent
    if len(sys.argv) not in (5,6):raise ValueError('parameters')
    cmd,rev,mask,limit=sys.argv[1:5];rev=int(rev);mask=int(mask)
    if cmd not in ('view','preview','apply','undo'):raise ValueError('mode')
    write=cmd in ('apply','undo')
    path=scope_target(root/'runs',sys.argv[5] if len(sys.argv)==6 else None,write)
    with closing(sqlite3.connect(path.as_uri()+('?mode=rw' if write else '?mode=ro'),uri=True)) as db:
        if write:deploy(db,rev,mask,cmd=='undo',lambda:scope_target(root/'runs',path.parent.name,True)==path)
        db.execute('BEGIN')
        result=view(db,int(limit))
        result["run"]=path.parent.name
        if cmd=='preview':result.update(sim=preview(db,mask))
        print(json.dumps(result,ensure_ascii=True))
