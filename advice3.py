"""Local, advisory mitigation selector. Never run model-generated text."""
import hashlib,uuid
from evidence import consecutive
import json,sys,datetime as dt,time,html,os,http.client,concurrent.futures,sqlite3
from pathlib import Path
from contextlib import closing
ROOT=Path(__file__).resolve().parent
PORTS={'Bielik':18772,'GPT-OSS':8772}
CHANNELS=['System','Application','Defender','Security']
# trigger, action(s), success criterion
HEALTH=('Service','Antivirus','Realtime','Signatures','EventLog')
BOOK={
'control':('Wskaźnik ochrony poza oczekiwanym stanem.', ['Sprawdź ten składnik w Zabezpieczeniach Windows. Zweryfikuj, czy stan wynika z zasady organizacji lub pracy innego programu ochronnego.'], 'Potwierdź uzgodniony stan bezpośrednio w ustawieniach ochrony i w kolejnym odczycie.'),
'unavailable':('Nie udało się potwierdzić stanu ochrony.', ['Sprawdź dostępność usługi i uprawnienia odczytu. Nie interpretuj braku danych jako wyłączenia ochrony.'], 'Potwierdź odczyt na koncie monitora.'),
'response':('Defender zgłosił błąd działania lub zmianę ochrony w czasie rzeczywistym.', ['Sprawdź bieżący stan ochrony i historię działań w Zabezpieczeniach Windows.'], 'Operator potwierdza w historii działania oraz aktualny stan ochrony. Historyczny sygnał nie rozstrzyga stanu bieżącego.'),
'profile':('Profil Zapory Windows jest wyłączony.', ['Sprawdź stan profilu w Zabezpieczeniach Windows i uzgodnij go z administratorem zasad.'], 'Potwierdź zgodność z zasadami organizacji odrębnym odczytem stanu profilu.'),
'unknown_fw':('Nie odczytano profili Zapory Windows.', ['Sprawdź dostępność odczytu w Zabezpieczeniach Windows.'], 'Potwierdź stan trzech profili. Brak danych nie dowodzi wyłączenia ochrony.'),
'access':('Windows odmówił odczytu.', ['Sprawdź odczyt tego kanału na tym samym koncie i w tej samej sesji co monitor. Poproś administratora o weryfikację minimalnego prawa odczytu.','Zgłoś administratorowi kod odmowy i nazwę kanału. Zachowaj historię braków.'], 'Trzy kolejne pełne odczyty bez odmowy. Pusta odpowiedź jest poprawna, jeśli zapytanie się powiodło.'),
'missing':('Kanał nie został znaleziony.', ['Zweryfikuj nazwę i dostępność kanału w Podglądzie zdarzeń.'], 'Kanał istnieje i trzy kolejne zapytania kończą się powodzeniem.'),
'failure':('Nie udało się odczytać dziennika. Przyczyna pozostaje nieustalona.', ['Porównaj wynik z odczytem w Podglądzie zdarzeń w tej samej sesji. Zachowaj kod wyjątku.'], 'Trzy kolejne pełne odczyty po usunięciu przyczyny.'),
'gap':('Zmieniła się ciągłość numeracji rekordów.', ['Oznacz przerwę w raporcie i porównaj przedział z niezależnym archiwum, jeśli istnieje.'], 'Trzy pełne odczyty potwierdzają wznowienie. Historyczny brak wymaga oddzielnej weryfikacji.'),
'queue':('Czytnik ma zaległe rekordy.', ['Sprawdź, czy kolejka maleje przy następnych pobraniach. Nie pomijaj rekordów.'], 'Trzy pełne odczyty bez zaległości.'),
'defender':('Defender zarejestrował zdarzenie 1116.', ['Otwórz Historię ochrony i sprawdź nazwę wykrycia, czas oraz rzeczywisty wynik reakcji.','Przekaż zdarzenie operatorowi do oceny w Historii ochrony. Nie uznawaj samej detekcji za usunięcie zagrożenia.'], 'Operator potwierdza wynik działania Defendera dla tego wykrycia. Cisza w logach nie zamyka sprawy.'),
'critical':('Wystąpiło zdarzenie poziomu krytycznego.', ['Sprawdź w Podglądzie zdarzeń źródło, czas, identyfikator i rzeczywisty wpływ na aplikację.'], 'Potwierdź przyczynę i przywrócenie działania usługi niezależnym pomiarem.'),
'error':('Zarejestrowano zdarzenie poziomu błędu.', ['Sprawdź dostawcę i identyfikator najczęstszego błędu w tym oknie. Porównaj z dostępnością usługi.','Skoreluj błąd z sąsiednimi zdarzeniami i sprawdź wpływ na pracę użytkownika.'], 'Operator porównuje funkcjonowanie aplikacji przed i po interwencji.')}
QUESTION='Które działanie ograniczy ryzyko w tym konkretnym oknie i jak sprawdzić, czy pomogło? Czego brakuje do rozstrzygnięcia?'
def detect(channels):
    if len(channels)!=4:raise ValueError('channels')
    out=[]
    if 'protection' in channels[0]:
        for name in HEALTH:
            val=channels[0]['protection'].get(name)
            if val is not True:
                k='control' if val is False else 'unavailable'
                out.append(dict(channel=name,kind=k,ids=[],cause=BOOK[k][0]))
    profiles=channels[0].get('profiles',{})
    for k in ('Domain','Private','Public'):
        if profiles.get(k) is not True:
            kind='profile' if profiles.get(k) is False else 'unknown_fw'
            out.append(dict(channel=k,kind=kind,ids=[],cause=BOOK[kind][0]))
    for name,c in zip(CHANNELS,channels):
        def add(kind,ids=None):
            out.append(dict(channel=name,kind=kind,ids=ids or [],cause=BOOK[kind][0]))
        if not c['ok']:
            add({'denied':'access','not_found':'missing'}.get(c.get('category'),'failure'))
            continue
        if c['gap']:add('gap')
        if c['more']:add('queue')
        groups=[(int(k.split('/')[0]),int(k.split('/')[1]),int(n)) for k,n in c['groups'].items()]
        if name=='Defender' and any(i==1116 for i,_,_ in groups):add('defender',[1116])
        extra=sorted({i for i,_,_ in groups if i in (1118,5001)})
        if name=='Defender' and extra:add('response',extra)
        for kind,level in [('critical',1),('error',2)]:
            top=sorted([(n,i) for i,l,n in groups if l==level and not(name=='Defender' and i==1116)],reverse=True)
            if top:add(kind,[i for n,i in top[:3]])
    return out
def ask(port,issue):
    def request(method,path,body=None):
        with closing(http.client.HTTPConnection('127.0.0.1',port,timeout=4)) as conn:
            conn.request(method,path,body=json.dumps(body).encode() if body else None,headers={'Content-Type':'application/json'})
            res=conn.getresponse()
            if res.status!=200:raise ValueError()
            return json.loads(res.read(262144))
    try:
        model=request('GET','/v1/models')['data'][0]['id']
        options={k:v[1] for k,v in BOOK.items()}
        schema={'type':'object','additionalProperties':False,'required':['action','option','verify'],'properties':{
            'action':{'type':'string','enum':list(BOOK)+['unknown']},'option':{'type':'integer','enum':[1,2]},'verify':{'type':'string','enum':list(BOOK)+['unknown']}}}
        fact={k:issue[k] for k in ('channel','ids','cause')}
        question=dict(obserwacja=fact,dzialania=options,potwierdzenia={k:v[2] for k,v in BOOK.items()})
        system=QUESTION+' Wybierz kod działania action oraz numer option od 1. Osobno wybierz kod kryterium verify. Jeśli brak podstaw, wybierz unknown. Tylko JSON. Nie przypisuj intencji ani nie wykonuj poleceń.'
        reply=request('POST','/v1/chat/completions',dict(model=model,messages=[dict(role='system',content=system),dict(role='user',content=json.dumps(question,ensure_ascii=False))],max_tokens=512,temperature=0,reasoning_effort='low',response_format=dict(type='json_schema',json_schema=dict(name='mitigation',strict=True,schema=schema))))
        c=reply['choices'][0]
        if reply.get('model')!=model:return dict(status='Inny model',code='identity')
        if c['finish_reason']!='stop':return dict(status='Odpowiedź niepełna',code='truncated')
        return validate(json.loads(c['message']['content']),issue['kind'])
    except (ValueError,TypeError,KeyError,IndexError):return dict(status='Nieprawidłowy format',code='format')
    except Exception:return dict(status='Brak potwierdzonej odpowiedzi',code='transport')
def validate(r,kind):
    if type(r)!=dict or set(r)!={'action','option','verify'} or type(r['option'])!=int:
        return dict(status='Nieprawidłowy format',code='format')
    if 'unknown' in (r['action'],r['verify']):return dict(status='Brak rozstrzygnięcia',code='unknown')
    if set(r)!={'action','option','verify'} or r['action']!=kind or r['verify']!=kind or type(r['option'])!=int or not 1<=r['option']<=len(BOOK[kind][1]):
        return dict(status='Niezgodność z dowodami',code='mismatch')
    return dict(status='Zgodne z katalogiem',code='valid',action=BOOK[kind][1][r['option']-1],verification=BOOK[kind][2])
def build(channels,prev,call=ask,sample=None,run=None,revision=None):
    now=time.time()
    findings=detect(channels)
    prior={x['channel']+'-'+x['kind']:x for x in prev.get('issues',[])}
    active=[]
    for issue in findings:
        kind=issue['kind'];key=issue['channel']+'-'+kind
        old=prior.get(key,{})
        if 'restored' in old:old={}
        issue.update(streak=old.get('streak',0)+1,verification=BOOK[kind][2],baseline=BOOK[kind][1][0],answers={},asktime=0)
        signature=hashlib.sha256(json.dumps([run,revision,'advice2',issue['channel'],kind,issue['ids'],BOOK[kind]],ensure_ascii=True).encode()).hexdigest()
        issue.update(binding=signature,origin=None,presentations=0,executed=None,effect=None)
        if old.get('binding')==signature and old.get('answers') and old.get('origin'):
            issue.update(origin=old['origin'],presentations=old['presentations']+1)
            issue.update(answers=old['answers'],asktime=old['asktime'])
        active.append(issue)
    for name,c in zip(CHANNELS,channels):
        if not c['ok'] or c['gap'] or c['more']:continue
        for kind in ('access','missing','failure','queue','gap'):
            old=prior.get(name+'-'+kind)
            if old and old.get('restored',0)<3:
                count=old.get('restored',0)+1 if consecutive(prev.get('sample'),sample) else 1
                active.append(dict(old,restored=count,answers={},confirmed=count==3))
    ranked=['defender','response','control','access','unavailable','profile','unknown_fw','missing','failure','critical','gap','queue','error']
    pending=[v for v in active if not v.get('restored') and now-v['asktime']> (900 if all('action' in a for a in v['answers'].values()) else 180)]
    if pending:
        item=min(pending,key=lambda v:(v['asktime']!=0,ranked.index(v['kind']),v['asktime']))
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            item['answers']=dict(zip(PORTS,pool.map(lambda port: call(port,item.copy()),PORTS.values())))
        item.update(asktime=now,origin=uuid.uuid4().hex,presentations=1)
    return dict(time=now,question=QUESTION,issues=active,sample=sample,revision=revision)
def save(path,data):
    temp=path.with_suffix('.tmp')
    temp.write_text(data,encoding='utf8')
    os.replace(temp,path)
def run(channels,folder,decision=None,sample=None,revision=None):
    folder.mkdir(exist_ok=True)
    file=folder/'last.json'
    try:old=json.loads(file.read_text(encoding='utf8'))
    except (OSError,ValueError):old={}
    data=build(channels,old,sample=sample,revision=revision,run=folder.parent.name)
    data["decision"]=decision
    line=json.dumps(data,ensure_ascii=False)
    save(file,line)
    with (folder/'history.jsonl').open('a',encoding='utf8') as f:f.write(line+'\n')
    return data
if __name__=='__main__':
    run(json.load(sys.stdin),ROOT/'advice')
