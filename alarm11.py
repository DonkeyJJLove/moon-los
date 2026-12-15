"""Read-only, deterministic triage. No subjects or raw event messages."""
import datetime as dt
import sqlite3,json,sys,re,hashlib
from pathlib import Path
from statistics import median
from contextlib import closing
ROOT=Path(__file__).resolve().parent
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
        rows.append(m+'   •   '+labels.get(v.get('host'),'brak oceny')+'   •   '+str(v.get('ms','—'))+' ms')
    rows.extend(['','Rejestr aplikacji   •   '+str(decision or 'brak decyzji'),
                 'Autor   '+str(agent or '—')+'    Wniosek   '+str(prop or '—')+'    Wpis   '+str(note or '—')+'    Polityka   '+str(rev if rev is not None else '—'),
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

def alerts(db,limit):
    if limit not in (15,60,120,360,1440,4320):raise ValueError()
    records=db.execute('''select c.i,c.utc,c.channels,c.host,c.answer,a.decision,a.proposed,n.kind,a.cycle_hash,n.digest,a.agent,b.rev,p.mask from cycles c
    left join actions a using(i) left join notes n using(i) left join bindings b using(i) left join policies p on p.rev=b.rev
    where c.answer is not null order by c.i desc limit ?''',(limit+20,)).fetchall()[::-1]
    result=[];hist=[[] for _ in range(4)]
    baseline=[];previous={};priorTime=None
    for pos,(i,utc,ch,h,answer,decision,prop,note,digest,nd,agent,rev,mask) in enumerate(records):
        def add(rank,key,title,details,next_step):
            indices=[j for j,c in enumerate(channels) if not complete(c)] if key=='gap' else list(range(4))
            if key.startswith('burst'):details+='   •   próg ≥100 i ≥8 × max(1, mediana)'
            result.append(dict(number=i+1,time=utc,rank=rank,key=key,title=title,details=details,step=next_step,
                facts=facts(channels,agents,decision,prop,note,agent,rev),impact=impact(key),
                after=followup(records[pos+1:pos+4],indices)))
        channels=json.loads(ch);agents=json.loads(answer)
        now=dt.datetime.fromisoformat(utc)
        if priorTime is None or not 0<(now-priorTime).total_seconds()<=90:
            baseline.clear();previous={};hist=[[] for _ in range(4)]
        priorTime=now
        missing=[]
        for j,(name,f) in enumerate(zip(['System','Application','Defender','Security'],channels)):
            if not f['ok'] or f['gap'] or f['more']:
                missing.append(name);hist[j].clear();continue
            groups=f['groups'];count=f['count'];base=hist[j][-20:]
            if j==2 and any(k.split('/')[0] in ('1116','1118','5001') for k in groups):
                add(3,'def','Defender wymaga weryfikacji',', '.join(k+' × '+str(v) for k,v in groups.items() if k.split('/')[0] in ('1116','1118','5001')),'Otwórz historię ochrony i sprawdź wynik działania Defendera.')
            if count>=100 and len(base)>=5 and count>=8*max(1,median(base)):
                k,v=max(groups.items(),key=lambda z:z[1])
                add(2,'burst'+str(j),name+'   /   '+str(count)+' zdarzeń w oknie','ID '+k.split('/')[0]+' × '+str(v)+'   •   mediana z '+str(len(base))+' okien wynosi '+str(median(base))+'   •   sprawca nieustalony','Porównaj z aktywnością administracyjną w tej samej minucie. Sprawdź źródło w Podglądzie zdarzeń.')
            hist[j].append(count)
        controls={**channels[0].get('profiles',{}),**channels[0].get('protection',{})}
        changed=[k for k in ('Service','Antivirus','Realtime','Signatures','EventLog','Domain','Private','Public') if previous.get(k) is True and controls.get(k) is False]
        if changed:add(3,'change','Zmiana stanu ochrony','Włączone → wyłączone lub nieaktualne   •   '+', '.join(changed),'Sprawdź bieżący stan Windows oraz czy zmiana była planowana. Przyczyna nieustalona.')
        previous=controls
        if missing:baseline.clear()
        else:
            features=[set(f['groups']) for f in channels]
            if len(baseline)>=20:
                novel=[cur-set.union(*(r[j] for r in baseline[-20:])) for j,cur in enumerate(features)]
                names=['System','Application','Defender','Security']
                evidence=[names[j]+'  '+', '.join(sorted(a)[:4]) for j,a in enumerate(novel) if a]
                if len(evidence)>=2:
                    add(2,'novel','Nowy układ zdarzeń w kilku kanałach','ID / poziom niewidziane w 20 pełnych oknach   •   '+'   |   '.join(evidence),'Porównaj czasy i dostawców. Sprawdź planowe aktualizacje. Wspólne okno nie dowodzi wspólnej przyczyny.')
            baseline.append(features)
        if missing:add(1,'gap','Luka obserwacji','Niepełny odczyt   •   '+', '.join(missing),'Sprawdź dostęp i ciągłość kanału. Brak danych nie rozstrzyga o incydencie.')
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
    if not records:raise ValueError()
    first=records[-limit:][0][0]+1
    selected=[r for r in result if r['number']>=first]
    return dict(training=min(20,len(baseline)),last=records[-1][0]+1,time=records[-1][1],items=sorted(selected,key=lambda x:(-x['rank'],-x['number'])))
if __name__=='__main__':
    folder=ROOT/'runs';name=(folder/'last.txt').read_text().strip()
    if not re.fullmatch('[0-9]{8}T[0-9]{12}Z',name):raise ValueError()
    with closing(sqlite3.connect((folder/name/'data.sqlite').as_uri()+'?mode=ro',uri=True)) as db:
        print(json.dumps(dict(alerts(db,int(sys.argv[1])),run=name),ensure_ascii=True))
