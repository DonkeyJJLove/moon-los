"""Read-only, deterministic triage. No subjects or raw event messages."""
import datetime as dt
import math,sqlite3,json,sys,re,hashlib
from pathlib import Path
from statistics import median
from contextlib import closing
from collections import deque
if sys.flags.isolated:sys.path.insert(0,str(Path(__file__).resolve().parent))
ROOT=Path(__file__).resolve().parent
if ROOT.name in ("engine14","engine15","engine16","engine16.0.3","engine16.0.4","engine16.0.5","engine16.0.6","engine16.0.7","engine16.0.8","engine16.0.9","engine16.0.10","engine16.0.11","engine16.0.12","engine16.0.13"):ROOT=ROOT.parent
NAMES=('System','Application','Defender','Security')
def complete(c):
    return c['ok'] and not c['gap'] and not c['more']

def facts(channels,agents,decision,prop,note,agent,rev):
    rows=[]
    for name,c in zip(NAMES,channels):
        state=('odmowa dostępu' if c.get('category')=='denied' else 'brak odczytu' if not c['ok']
               else 'nieciągłość' if c['gap'] else 'zaległości' if c['more'] else 'pełny')
        rows.append(name+'   •   '+state+'   •   '+(str(c['count']) if c['ok'] else '—')+
                    ('   •   '+str(c['source']) if c.get('source') else ''))
        if c.get('root'):rows.append(str(c['root']))
        rows.extend('    ID / poziom   '+key+'   ×   '+str(n) for key,n in sorted(c['groups'].items(),key=lambda x:-x[1]))
    rows.append('')
    labels={-1:'luka',0:'bez wskazań',1:'błąd',2:'krytyczne',3:'Defender'}
    for m in ['Bielik','GPT-OSS']:
        v=agents.get(m) or {}
        rows.append(m+'   •   '+labels.get(v.get('host'),'brak oceny') if type(v.get('host')) is int else 'brak oceny'+'   •   '+str(v.get('ms','—'))+' ms')
    rows.extend(['','Rejestr aplikacji   •   '+str(decision or 'brak decyzji'),
                 'Autor   '+str(agent or '—')+'    Wniosek   '+str(prop or '—')+'    Wpis   '+str(note or '—')+'    Polityka   '+str(rev if rev is not None else 'nieustalona • kontrola' if decision else 'brak decyzji'),
                 'Decyzja dotyczy tylko rejestru. Modele oceniają okno według innej reguły niż wykrywanie odchyleń.',
                 'Archiwum zawiera grupy zdarzeń. Nie zawiera pełnych opisów ani tożsamości sprawcy.'])
    return '\r\n'.join(rows)

def impact(key):
    if key.startswith('burst'):return 'Wzrost liczby wpisów. Możliwe skumulowanie odczytów lub rzeczywisty wzrost aktywności. Liczba wpisów nie określa skutków.'
    return {
     'gap':'Ograniczona widoczność. Nie można wykluczyć zdarzeń w brakującym zakresie. Późniejsze odczyty nie usuwają tej luki.',
     'novel':'Zmiana względem historii. Powiązanie przyczynowe między kanałami oraz wpływ na system pozostają nieustalone.',
     'change':'Zmienił się sygnał ochrony. Sprawdź bieżący stan oraz autoryzację zmiany.',
     'critical':'Możliwa niedostępność usługi. Poziom zdarzenia nie przesądza o przyczynie.',
     'def':'Wskazanie Defendera. Wynik działania ochrony wymaga odrębnego sprawdzenia.',
     'split':'Brak wspólnej oceny. Rozbieżność wymaga ręcznego porównania danych.',
     'scope':'Zapis aplikacji wymaga kontroli względem zasad. Nie wynika z niego zmiana ustawień Windows.',
     'ledger':'Nie można potwierdzić spójności wpisu. Sprawdź historię działań aplikacji.'
    }.get(key,'Wpływ nieustalony.')

def followup(after,indices):
    seq=[]
    for n,t,raw,*_ in after[:3]:
        channels=json.loads(raw)
        seq.append('Okno '+str(n+1)+'   •   '+'   |   '.join(NAMES[j]+' '+(str(channels[j]['count']) if complete(channels[j]) else 'luka') for j in indices))
    return '\r\n'.join(seq) or 'Brak późniejszych pomiarów.'

def recovery(samples):
    """Retrospective evidence only. Do not feed subsequent windows into triage."""
    results={}
    for j in range(4):
        pending=[];streak=[];previous=None;start=None
        for number,stamp,channels in samples:
            if previous is None or number!=previous[0]+1 or not 0<(stamp-previous[1]).total_seconds()<=90:
                streak=[];start=None
            previous=number,stamp
            if not complete(channels[j]):
                streak=[]
                if start is None:start=number
                pending.append(number)
                results[number,j]=[start,number,None,0]
                continue
            start=None
            if not pending:continue
            streak.append(number)
            if len(streak)==3:
                for n in pending:results[n,j][2:]=[number,3]
                pending=[];streak=[]
        for n in pending:results[n,j][3]=len(streak)
        end=None
        for number,_,_ in reversed(samples):
            if (number,j) not in results:continue
            row=results[number,j]
            if end is None:end=number
            row[1]=end
            if row[0]==number:end=None
    return results

def recovery_text(states,number,indices):
    lines=[]
    for j in indices:
        first,last,confirmed,count=states[number,j]
        gap=f'{NAMES[j]}   •   okno #{first}' if first==last else f'{NAMES[j]}   •   seria #{first}–{last}   •   liczba okien {last-first+1}'
        check=(f'Powrót odczytu potwierdzony w oknach #{confirmed-2}–{confirmed}.' if confirmed else
               f'Brak potwierdzenia powrotu. Kolejne pełne odczyty {count}/3.')
        lines.append(gap+'\r\n'+check)
    return '\r\n'.join(lines)

def evidence_ids(ids,available):
    return type(ids) is list and bool(ids) and all(type(k) is str and k in available for k in ids)

HYPOTHESIS_QUESTION=("Co się zmieniło? Wskaż identyfikatory dowodów, alternatywne wyjaśnienie, "
                     "obserwację obalającą wniosek i najprostszy sposób sprawdzenia go na dostępnych danych. "
                     "Czego nie da się ustalić?")

def _packet_digest(packet):
    fields={k:v for k,v in packet.items() if k!='packet_id'}
    return hashlib.sha256(json.dumps(fields,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()

def hypothesis_packet(run,number,pairs,observations,revision):
    """Pure local design contract. No calls; bind the immutable data to run and revision."""
    if type(run) is not str or not run or type(revision) is not str or not revision:
        raise ValueError('run/revision')
    if type(number) is not int or number<1:raise ValueError('window')
    scope=hashlib.sha256(json.dumps([run,revision],separators=(',',':')).encode()).hexdigest()
    wanted={(number,j) for j in range(4)}
    for pair in pairs:
        wanted.update((n,j) for n in pair['windows'] for j in pair['sources'])
    evidence=[]
    for n,j in sorted(wanted):
        if type(n) is not int or not 1<=n<=number or type(j) is not int or not 0<=j<4:
            raise ValueError('future or invalid evidence')
        if n not in observations:continue
        row=observations[n];channel=row[j]
        ok=complete(channel)
        evidence.append(dict(evidence_id=f'{scope}:w{n}:{NAMES[j]}',window=n,channel=NAMES[j],
            complete=ok,count=channel['count'] if ok else None))
    packet=dict(run=run,projection=revision,window=number,question=HYPOTHESIS_QUESTION,evidence=evidence)
    packet['packet_id']=_packet_digest(packet)
    return packet

def validate_hypothesis(reply,packet,expected_model):
    """Check local packet binding, not independent proof of model identity or truth."""
    if type(reply) is not dict or type(packet) is not dict or type(expected_model) is not str or not expected_model:
        return False
    fields=('change','alternative','falsifier','check','unknown')
    try:
        if packet.get('packet_id')!=_packet_digest(packet):return False
        available={e['evidence_id'] for e in packet['evidence']}
        ids=reply.get('evidence_ids')
        return (set(reply)==set(fields)|{'evidence_ids','packet_id','model_id'}
                and reply['packet_id']==packet['packet_id'] and reply['model_id']==expected_model
                and evidence_ids(ids,available) and len(ids)==len(set(ids))
                and all(type(reply.get(k)) is str and 0<len(reply[k].strip())<=2000 for k in fields))
    except (TypeError,KeyError,ValueError):
        return False

def adjudicate_claims(reply,packet,expected_model):
    """Check atomic, structured claims. Never treat free prose as verified."""
    result=dict(status='invalid',facts=0,prose_verified=False,may_close=False)
    if type(reply) is not dict:return result
    legacy={name:value for name,value in reply.items() if name!='claims'}
    if not validate_hypothesis(legacy,packet,expected_model):return result
    claims=reply.get('claims')
    if claims is None:return dict(result,status='references_only')
    if type(claims) is not list or not claims:return result
    facts={e['evidence_id']:e for e in packet['evidence']}
    ids=set(legacy['evidence_ids'])
    if len(claims)!=len(ids) or len(facts)!=len(packet['evidence']):return result
    for claim in claims:
        if type(claim) is not dict or set(claim)!={'evidence_id','complete','count'}:return result
        eid=claim['evidence_id']
        if type(eid) is not str or eid not in ids:return result
        ids.remove(eid)
        fact=facts[eid]
        if (type(claim['complete']) is not bool or fact['complete'] is not claim['complete']
            or fact['window']>packet['window']):return result
        if claim['complete']:
            if type(claim['count']) is not int or claim['count']<0 or type(fact['count']) is not int:return result
        elif claim['count'] is not None:return result
        if claim['count']!=fact['count']:return result
    return dict(result,status='facts_matched',facts=len(claims))

def relation(current,history):
    """Fixed retrospective contrast. Never update a trained model from an alert."""
    if len(history)<20:return []
    return [(j,k) for j in range(4) for k in range(j+1,4)
        if current[j] and current[k] and any(x[j] for x in history) and any(x[k] for x in history)
        and not any(x[j] and x[k] for x in history)]

PAIR_KEYS=tuple((j,k) for j in range(4) for k in range(j+1,4))

class PairHistory:
    __slots__=('rows','a','b','both')
    def __init__(self):
        self.rows=deque();self.a=self.b=self.both=0
    def add(self,no,a,b):
        if len(self.rows)==20:
            _,x,y=self.rows.popleft()
            self.a-=x;self.b-=y;self.both-=x and y
        self.rows.append((no,a,b))
        self.a+=a;self.b+=b;self.both+=a and b

def pair_context(past,number,counts,broken,emit=True,trace=None):
    """Compact per-pair coverage; exact evidence windows for indications only."""
    if broken:past.clear()
    coverage=[];changes=[]
    for j,k in PAIR_KEYS:
        key=(j,k);a,b=counts[j],counts[k]
        if trace is not None:
            rows=list(past[key].rows) if key in past else []
            accepted=[r[0] for r in rows]
            trace['pair'+str(j)+str(k)]=dict(n=len(rows),accepted=accepted,
                excluded=[v for v in range(accepted[0],number) if v not in accepted] if accepted else [],
                reason='R1',current=[a,b],active=[[x,y] for _,x,y in rows],
                both=sum(x and y for _,x,y in rows))
        if a is None or b is None:
            past.pop(key,None);coverage.append(-1);continue
        history=past.get(key)
        if history is None:history=past[key]=PairHistory()
        n=len(history.rows);coverage.append(n)
        if n==20 and a and b and history.a and history.b and not history.both:
            if emit:
                last=history.rows[-1][0]
                changes.append(dict(sources=[j,k],n=n,before=[history.a,history.b],
                                    first=history.rows[0][0],last=last,
                                    windows=[x[0] for x in history.rows],available=True,changed=True,
                                    reference_age_windows=number-last,retained=number-last>1))
        else:
            history.add(number,bool(a),bool(b))
    return coverage,changes

class VersionEvidence(dict):
    def __init__(self,status,entries=None):
        super().__init__(entries or {})
        self.status=status
    def source_for(self,number):
        return self.get(number,{}).get('source',{
            'ok':'health.sqlite / evolution: brak rekordu dla okna',
            'missing_file':'health.sqlite: brak pliku',
            'schema':'health.sqlite: nieobsługiwany schemat evolution',
            'read_error':'health.sqlite: błąd odczytu'
        }[self.status])

def observer_versions(root,run):
    """Diagnostic projection records, never proof of the active monitor binary."""
    file=root/'diagnostics'/'health.sqlite'
    if not file.is_file():return VersionEvidence('missing_file')
    try:
        with closing(sqlite3.connect(file.as_uri()+'?mode=ro',uri=True,timeout=.25)) as db:
            db.execute('BEGIN')
            columns={r[1] for r in db.execute('pragma table_info(evolution)')}
            if not {'run','window_id','version'}<=columns:return VersionEvidence('schema')
            entries=db.execute('select window_id,version from evolution where run=?',(run,)).fetchall()
    except sqlite3.Error:return VersionEvidence('read_error')
    grouped={}
    for number,version in entries:grouped.setdefault(number,set()).add(version)
    return VersionEvidence('ok',{n:dict(version=next(iter(v)),source='health.sqlite / evolution, konkretny numer; wersja projekcji diagnostycznej, nie dowód wersji monitora')
            if len(v)==1 and all(type(x) is int and x>0 for x in v) else dict(version=None,source='health.sqlite / evolution: sprzeczne lub nieprawidłowe wersje projekcji')
            for n,v in grouped.items()})

def episode_groups(items,points):
    """Presentation grouping only: never replace stable raw case keys."""
    index={p['number']:p for p in points}
    groups=[];latest={}
    for s in sorted(items,key=lambda x:(x['number'],x['key'])):
        # Group only consecutive same-kind signals with the same exact reference.
        # A nonconsecutive or changed basis is a new presentation episode, not new proof.
        basis=tuple((tuple(p['sources']),tuple(p['windows'])) for p in s.get('relations',[]))
        key=(s['key'],tuple(s['sources']),basis)
        matching=latest.get(key)
        groupable=s['key']=='gap' or s['key'] in ('relation','novel') and bool(basis)
        if groupable and matching and matching['last']+1==s['number'] and not index[s['number']]['broken']:
            matching['last']=s['number'];matching['windows'].append(s['number'])
        else:
            group=dict(key=s['key'],sources=s['sources'],first=s['number'],last=s['number'],windows=[s['number']])
            groups.append(group);latest[key]=group
    return groups

def seed_pairs(db,first_index):
    """Exact suffix seeding. A gap or twenty consecutive non-both readings
    synchronizes that pair regardless of the older state; never truncate a
    frozen reference merely because it predates the visible range.
    """
    query='select i,utc,channels from cycles where answer is not null and i<? order by i desc'
    pending=set(PAIR_KEYS);streak={k:0 for k in PAIR_KEYS}
    suffix=[];newer=None;earliest=None
    for i,utc,raw in db.execute(query,(first_index,)):
        t=dt.datetime.fromisoformat(utc);number=i+1
        if newer is not None and (newer[0]!=number+1 or not 0<(newer[1]-t).total_seconds()<=90):
            break
        counts=[c['count'] if complete(c) else None for c in json.loads(raw)]
        # Keep a bounded compact buffer; rare arbitrarily old retained history
        # can be streamed once more without growing memory indefinitely.
        if len(suffix)<513:suffix.append((number,t,counts))
        earliest=i;newer=number,t
        for j,k in tuple(pending):
            a,b=counts[j],counts[k];key=j,k
            if a is None or b is None:pending.remove(key)
            elif a and b:streak[key]=0
            else:
                streak[key]+=1
                if streak[key]==20:pending.remove(key)
        if not pending:break
    history={};last=None
    if earliest is None:return history,last
    if len(suffix)<=512:
        rows=reversed(suffix)
    else:
        rows=((i+1,dt.datetime.fromisoformat(utc),[c['count'] if complete(c) else None for c in json.loads(raw)])
              for i,utc,raw in db.execute('select i,utc,channels from cycles where answer is not null and i>=? and i<? order by i',(earliest,first_index)))
    for number,t,counts in rows:
        broken=last is not None and (number!=last[0]+1 or not 0<(t-last[1]).total_seconds()<=90)
        pair_context(history,number,counts,broken,emit=False)
        last=number,t
    return history,last

def projection(db,records,samples,result,limit,versions=None,trace=None):
    points=[];past=[];extra=[];last=None
    pair_history,pair_last=seed_pairs(db,records[0][0])
    versions={} if versions is None else versions
    totals=dict(valid=[0,0],match=[0,0],lab=[0,0],agree=0,verified=0,review=0,unbound=0,missing=0,allow=0,hold=0,notes=0)
    whole=db.execute('select start,deadline from config').fetchone()
    names=['Bielik','GPT-OSS']
    ids=['bielik-research-q8','gpt-oss-20b-MXFP4.gguf']
    for pos,(no,t,cc) in enumerate(samples):
        i,utc,ch,h,answer,decision,prop,note,digest,nd,agent,rev,mask,lab=records[pos]
        broken=last is not None and (no!=last[0]+1 or not 0<(t-last[1]).total_seconds()<=90)
        if broken:past=[]
        last=no,t
        missing=[j for j,x in enumerate(cc) if not complete(x)]
        counts=[None if j in missing else x['count'] for j,x in enumerate(cc)]
        current=[bool(x) for x in counts]
        prior=past[-20:]
        pair_broken=pair_last is not None and (no!=pair_last[0]+1 or not 0<(t-pair_last[1]).total_seconds()<=90)
        pair_n,changes=pair_context(pair_history,no,counts,pair_broken,trace=trace if pos==len(samples)-1 else None)
        pair_last=no,t
        pairs=[b["sources"] for b in changes]
        before=[sum(x[1][j] for x in prior) for j in range(4)]
        if missing:past=[]
        else:
            past.append((no,current))
            past=past[-20:]
        if pos<len(samples)-limit:continue
        model=json.loads(answer)
        host=json.loads(h);test=json.loads(lab)
        ref=3 if host.get('defender_1116') else 2 if host.get('critical') else 1 if host.get('errors') else -1 if missing else 0
        votes=[];identified=True
        for j,m in enumerate(names):
            r=model.get(m) or {};v=r.get('host')
            valid=type(v) is int and -1<=v<=3
            totals['valid'][j]+=valid
            totals['match'][j]+=valid and v==ref
            totals['lab'][j]+=type(r.get('lab')) is int and r['lab']==test.get('row')
            identified &= r.get('model')==ids[j]
            votes.append(v if valid else None)
        totals['agree']+=None not in votes and votes[0]==votes[1]
        totals['verified']+=None not in votes and identified
        totals['review']+=bool(ref or missing or not test.get('correct') or votes!=[ref,ref])
        totals['unbound']+=bool(decision and (rev is None or mask is None))
        totals['missing']+=not decision
        totals['allow']+=decision=='ALLOW'
        totals['hold']+=decision=='HOLD'
        totals['notes']+=bool(decision=='ALLOW' and note and note==prop and digest==nd==hashlib.sha256(json.dumps((utc,ch,h,answer)).encode()).hexdigest())
        if pairs:
            channels=sorted(set(j for pair in pairs for j in pair))
            extra.append(dict(number=no,time=utc,key='relation',rank=2,title='Nowe współwystąpienie',
                details='W 20 wcześniejszych pełnych odczytach danej pary kanały były aktywne osobno. Teraz razem: '+', '.join(NAMES[j]+' + '+NAMES[k] for j,k in pairs),
                relations=changes,
                facts=facts(cc,model,decision,prop,note,agent,rev),sources=channels,
                impact='Zmiana współwystępowania. Brak dowodu wspólnej przyczyny lub szkody.',
                step='Porównaj z harmonogramem i poprzednim okresem. Sprawdź wspólne źródło danych.',
                after=followup(records[pos+1:pos+4],channels)))
        points.append(dict(number=no,time=utc,counts=counts,broken=broken,prior=len(prior),before=before,
            decision=decision,proposed=prop,monitor=cc[0].get('observer',{}).get('build'),
            session=cc[0].get('observer',{}).get('session'),
            backlog=[j for j,x in enumerate(cc) if x['more']],denied=[j for j,x in enumerate(cc) if x.get('category')=='denied'],
            votes=votes,unbound=bool(decision and (rev is None or mask is None)),pair_n=pair_n,pairs=changes,
            observer=versions.get(no,{}).get("version"),observer_source=versions.source_for(no) if isinstance(versions,VersionEvidence) else versions.get(no,{}).get("source","nieustalona"),
            model_ids=[(model.get(m) or {}).get("model") for m in names]))
    if whole and samples:
        start,end=whole
        observed=max(0,int((samples[-1][1].timestamp()-start)//60)+1)
        totals['expected']=observed if end is None else min(observed,math.ceil((end-start)/60))
    shared={x['number']:x for x in result if x['key']=='novel'}
    totals['relations']=len(extra)
    for x in extra:
        if x['number'] in shared:
            match=shared[x['number']]
            match['details']+='  •  '+x['details']
            match['relations']=x['relations']
            match['sources']=sorted(set(match['sources']+x['sources']))
    return dict(points=points,extra=[x for x in extra if x['number'] not in shared],totals=totals)

def alerts(db,limit,versions=None,through=None,trace=None):
    if limit not in (15,60,120,360,1440,4320):raise ValueError()
    records=db.execute('''select c.i,c.utc,c.channels,c.host,c.answer,a.decision,a.proposed,n.kind,a.cycle_hash,n.digest,a.agent,b.rev,p.mask,c.lab from cycles c
    left join actions a using(i) left join notes n using(i) left join bindings b using(i) left join policies p on p.rev=b.rev
    where c.answer is not null and (? is null or c.i<=?) order by c.i desc limit ?''',(through,through,limit+20,)).fetchall()[::-1]
    samples=[(r[0]+1,dt.datetime.fromisoformat(r[1]),json.loads(r[2])) for r in records]
    states=recovery(samples)
    result=[];hist=[[] for _ in range(4)]
    baseline=[];previous={};priorTime=None
    for pos,(i,utc,ch,h,answer,decision,prop,note,digest,nd,agent,rev,mask,lab) in enumerate(records):
        def add(rank,key,title,details,next_step):
            indices=[j for j,c in enumerate(channels) if not complete(c)] if key=='gap' else list(range(4))
            if key.startswith('burst'):indices=[int(key[-1])]
            elif key=='def':indices=[2]
            elif key=='novel':indices=[j for j,x in enumerate(novel) if x]
            if key.startswith('burst'):details+='   •   próg ≥100 i ≥8 × max(1, mediana)'
            result.append(dict(number=i+1,time=utc,sources=indices,rank=rank,key=key,title=title,details=details,step=next_step,
                facts=facts(channels,agents,decision,prop,note,agent,rev),impact=impact(key),
                recovery=recovery_text(states,i+1,indices) if key=='gap' else '',
                after=followup(records[pos+1:pos+4],indices)))
        _,now,channels=samples[pos];agents=json.loads(answer)
        if priorTime is None or samples[pos-1][0]!=i or not 0<(now-priorTime).total_seconds()<=90:
            baseline.clear();previous={};hist=[[] for _ in range(4)]
        priorTime=now
        explain=trace is not None and pos==len(records)-1
        if explain:
            trace['novel']=dict(n=len(baseline),accepted=list(range(i+1-len(baseline),i+1)),groups=None)
            trace['change']=dict(before=previous)
        missing=[]
        for j,(name,f) in enumerate(zip(['System','Application','Defender','Security'],channels)):
            if explain:
                values=hist[j][-20:]
                trace['burst'+str(j)]=dict(n=len(values),accepted=list(range(i+1-len(values),i+1)),
                    counts=values,median=str(median(values)) if values else None,
                    threshold=max(100,int(8*max(1,median(values)))) if len(values)>=5 else None)
            if not f['ok'] or f['gap'] or f['more']:
                missing.append(name);hist[j].clear();continue
            groups=f['groups'];count=f['count'];base=hist[j][-20:]
            if j==2 and any(k.split('/')[0] in ('1116','1118','5001') for k in groups):
                add(3,'def','Defender wymaga weryfikacji',', '.join(k+' × '+str(v) for k,v in groups.items() if k.split('/')[0] in ('1116','1118','5001')),'Otwórz historię ochrony i sprawdź wynik działania Defendera.')
            if count>=100 and len(base)>=5 and count>=8*max(1,median(base)):
                k,v=max(groups.items(),key=lambda z:z[1])
                add(2,'burst'+str(j),name+'   /   '+str(count)+' zdarzeń w oknie','ID '+k.split('/')[0]+' × '+str(v)+'   •   mediana z '+str(len(base))+' okien wynosi '+str(median(base))+'   •   sprawca nieustalony','Porównaj z aktywnością administracyjną w tej samej minucie. Sprawdź źródło w Podglądzie zdarzeń.')
            hist[j].append(count)
            if len(hist[j])>20:hist[j].pop(0)
        controls={**channels[0].get('profiles',{}),**channels[0].get('protection',{})}
        changed=[k for k in ('Service','Antivirus','Realtime','Signatures','EventLog','Domain','Private','Public') if previous.get(k) is True and controls.get(k) is False]
        if explain:trace['change'].update(after=controls,changed=changed)
        if changed:add(3,'change','Zmiana stanu ochrony','Włączone → wyłączone lub nieaktualne   •   '+', '.join(changed),'Sprawdź bieżący stan Windows oraz czy zmiana była planowana. Przyczyna nieustalona.')
        previous=controls
        if missing:baseline.clear()
        else:
            features=[set(f['groups']) for f in channels]
            if len(baseline)>=20:
                novel=[cur-set.union(*(r[j] for r in baseline[-20:])) for j,cur in enumerate(features)]
                if explain:trace['novel']['groups']=[sorted(g) for g in novel]
                names=['System','Application','Defender','Security']
                evidence=[names[j]+'  '+', '.join(sorted(a)[:4]) for j,a in enumerate(novel) if a]
                if len(evidence)>=2:
                    add(2,'novel','Nowy układ zdarzeń w kilku kanałach','ID / poziom niewidziane w 20 pełnych oknach   •   '+'   |   '.join(evidence),'Porównaj czasy i dostawców. Sprawdź planowe aktualizacje. Wspólne okno nie dowodzi wspólnej przyczyny.')
            baseline.append(features)
            if len(baseline)>20:baseline.pop(0)
        if missing:
            reasons=[]
            for channel,f in zip(NAMES,channels):
                if complete(f):continue
                why='odmowa dostępu' if f.get('category')=='denied' else 'brak odczytu' if not f['ok'] else 'zaległości' if f['more'] else 'nieciągłość'
                reasons.append(channel+' — '+why)
            add(1,'gap','Luka obserwacji','   •   '.join(reasons),'Sprawdź dostęp i ciągłość kanału. Brak danych nie rozstrzyga o incydencie.')
        if any(k.endswith('/1') for f in channels for k in f['groups']):add(2,'critical','Zdarzenie krytyczne Windows','Wykryto zdarzenie poziomu 1. Przyczyna nieustalona.','Sprawdź dostawcę i wpływ zdarzenia na pracę systemu.')
        if rev is not None and decision:
            binding=hashlib.sha256(json.dumps((utc,ch,h,answer)).encode()).hexdigest()
            if binding!=digest or (note and (decision!='ALLOW' or prop!=note or digest!=nd)) or (decision=='ALLOW' and not note):
                add(3,'ledger','Niespójność decyzji i wpisu agenta','Decyzja '+decision+'   •   odczyt wpisu '+str(note)+'   •   wersja '+str(rev),'Porównaj ślad decyzji, skrót i faktyczny wpis w rejestrze aplikacji.')
            elif note and mask is not None and agent in ('Bielik','GPT-OSS'):
                bit=2*int(agent=='GPT-OSS')+int(note=='summary')
                if not mask&(1<<bit) or (missing and (note=='summary' or not mask&16)):
                    add(3,'scope','Wpis poza zakresem agenta',agent+'   •   '+note+'   •   wersja zasad '+str(rev),'Sprawdź obowiązującą wersję zakresu i historię wpisów.')
        votes=[agents.get(m,{}).get('host') for m in ['Bielik','GPT-OSS']]
        if all(type(x)==int for x in votes) and votes[0]!=votes[1]:
            add(1,'split','Rozbieżne oceny modeli','Bielik i GPT-OSS przypisały różne priorytety.','Porównaj odpowiedzi z danymi wejściowymi.')
    if not records:return dict(training=0,last=0,time='',items=[],points=[],extra=[],totals={})
    first=records[-limit:][0][0]+1
    selected=[r for r in result if r['number']>=first]
    projected=projection(db,records,samples,selected,limit,versions,trace)
    projected['episodes']=episode_groups(selected+projected['extra'],projected['points'])
    return dict(**projected,training=min(20,len(baseline)),last=records[-1][0]+1,time=records[-1][1],items=sorted(selected,key=lambda x:(-x['rank'],-x['number'])))
def shadow_replay(db,versions=None,through=None):
    """Single full prefix for all views. Never train on a page of history."""
    from evidence import explore,forecast_audit
    n=db.execute("select count(*) from cycles where answer is not null and (? is null or i<=?)",
                 (through,through)).fetchone()[0]
    if n>4320:raise ValueError("full replay unavailable")
    full=alerts(db,4320,versions,through)
    if len(full['points'])!=n:raise ValueError("incomplete projection")
    blocked={p['number'] for p in full['items']+full['extra']}
    from semantics import replay
    base=dict(forecast_audit(explore(full['points'],blocked)))
    return replay(db,full['points'],base,through)

if __name__=='__main__':
    from scope3 import scope_target
    folder=ROOT/'runs'
    path=scope_target(folder,None,False)
    name=path.parent.name
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
        db.execute("BEGIN")
        limit=int(sys.argv[1]);versions=observer_versions(ROOT,name)
        output=alerts(db,limit,versions)
        if '--shadow' in sys.argv and output['points']:
            from evidence import describe
            replay=shadow_replay(db,versions)
            db.rollback()
            selected={p['number']:p for p in output['points']}
            for i,data in replay.items():
                if i in selected:
                    from semantics import show,display_trace
                    selected[i]['hypothesis']=show(data['semantic'])+'\r\n\r\n'+describe(data)
                    selected[i]['operation']=display_trace(data['trace'])
        print(json.dumps(dict(output,run=name),ensure_ascii=True))
