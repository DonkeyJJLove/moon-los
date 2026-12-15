"""Private, read-only snapshot for the native form. No joins to the main experiment."""
import datetime as dt
import json
import hashlib
import sqlite3
import sys
import time
from contextlib import closing
from pathlib import Path
if sys.flags.isolated:
    sys.path.insert(0,str(Path(__file__).resolve().parent))
from arena_observer import project,evaluate

def snapshot(folder):
    folder=folder.resolve()
    rows=[]
    start=time.perf_counter()
    if (folder/'desk.sqlite').exists():
        with closing(sqlite3.connect((folder/'desk.sqlite').as_uri()+'?mode=ro',uri=True,timeout=1)) as db:
            rows=[(k,t,json.loads(p)) for k,t,p in db.execute('select * from telemetry order by id desc limit 120')][::-1]
    observed={}
    lag={}
    plans=(folder/'plans.txt').read_text().splitlines() if (folder/'plans.txt').exists() else []
    variant=plans[-1].split('|')[1] if plans else 'E'
    if (folder/'proof.sqlite').exists():
        with closing(sqlite3.connect((folder/'proof.sqlite').as_uri()+'?mode=ro',uri=True)) as db:
            for k,x,ms in db.execute('select id,payload,lag_ms from proof order by id desc limit 120'):
                observed[k]=json.loads(x)
                lag[k]=ms
    rows=[(k,t,observed.get(k,x)) for k,t,x in rows]
    result=project(rows)
    state={}
    if (folder/'state.json').exists():
        state=json.loads((folder/'state.json').read_text(encoding='utf8'))
    age=(dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(state['utc'])).total_seconds() if state else None
    live=age is not None and 0<=age<6 and not (folder/'stop').exists()
    status='BRAK OBSERWACJI' if not state else 'STALE'
    tick=folder/'watch.tick'
    watching=tick.exists() and 0<=time.time()-tick.stat().st_mtime<6 and live
    if live and not watching:status='BRAK OBSERWACJI'
    if watching:
        status='BRAK PODSTAWY PORÓWNANIA' if len(rows)<4 else 'CZĘŚCIOWE POKRYCIE'
    tabs=[[] for _ in range(12)]
    def add(i,name,value,detail):
        tabs[i].append([str(name),str(value),str(detail)])
    add(0,'ARENA WWW 1.0',status,'Praca lokalna • historia ostatnich 120 operacji • osobna baza desk.sqlite')
    add(0,'Proces',state.get('pid','—'),str(state))
    add(0,'Obserwator 15.2',str(len(rows))+' odczytów',f'Projekcja {1000*(time.perf_counter()-start):.3f} ms z odczytem bazy')
    pending=sum(k not in observed for k,_,_ in rows)
    add(0,'Oczekujące w zakresie',pending,'Ostatnie 120 operacji • nie mierzy zaległości poza zakresem.')
    for entry in reversed(plans[-20:]):
        add(11,'Wersja podglądu',entry,'Osobny wariant bez zmiany decyzji obserwatora.')
    add(0,'Alerty WWW',len(result['alerts']),'Hunter obejmuje też nierozstrzygnięte operacje.')
    sources={'HTTP':'http','Zapis biznesowy':'ticket','Baza':'db','Błędy HTTP':'http','Czas':'ms','CPU procesu':'load',
             'Proces':None,'Kolejka':None,'Obserwator':None}
    for name,field in sources.items():
        state_name='MISSING'
        if name=='Kolejka' and rows:state_name='OBSERVED'
        if name=='Obserwator' and observed:state_name='VERIFIED' if watching and not pending else 'STALE'
        elif name=='Proces' and state:state_name='OBSERVED' if live else 'STALE'
        elif field and rows:
            vals=[r[2][field] for r in rows if r[2][field] is not None]
            state_name=('OBSERVED' if field=='load' else 'DECISION_RELEVANT') if vals else 'UNRESOLVED'
            if not live:state_name='STALE'
        detail=f'Pole {field or name} • stan dotyczy lokalnej projekcji. Wspólne źródło HTTP i błędów. Brak niezależnego pomiaru kolejki.'
        add(2,name,state_name,detail)
        if state_name not in ('DECISION_RELEVANT','VERIFIED'):
            add(7,name,state_name,detail+' Sprawdź najpierw świeżość i dostępność. Nie wyciągaj wniosku z braku zdarzeń.')
    for e in reversed(result['events']):
        x=e['evidence']
        key='#'+str(e['id'])
        proof=f"{key} • {e['utc']} • obiekt {x['ticket']} • potwierdzenie {x['receipt']}\nStan {x['status']} / historia {x['history']} • reguła {e['rule']} → {e['reason']}\nPrzed {e['before']} • po {e['after']}\n"+json.dumps(x,ensure_ascii=False)
        proof+='\nOdczyt obserwatora po '+str(lag.get(e['id'],'—'))+' ms • podgląd '+variant+' → '+evaluate(x,variant)[1]
        item=(key+' / HTTP '+str(x['http']),e['reason'],proof)
        for i in (1,3,11):add(i,*item)
        if x['ticket']:add(4,*item)
        if e['decision']!=0:
            add(7,key,e['reason'],proof+'\nHipoteza • odpowiedź lub dowód zapisu odbiega od oczekiwań. Alternatywa • niepełny zapis obserwatora. Sprawdź historię i sąsiednie operacje. Odrzuć hipotezę o utracie zmiany po potwierdzeniu zgodności odczytu zwrotnego. Skutek dla użytkownika nieustalony.')
    if rows:
        k,t,x=rows[-1]
        for j,(name,meaning) in enumerate([
          ('Źródło','desk.sqlite / telemetry'),('Zdarzenie','odpowiedź HTTP i zapis'),
          ('Relacja','zgłoszenie ↔ potwierdzenie'),('Niezmiennik','status zgodny z historią'),
          ('Metaniezmiennik','pełna droga dowodowa'),('Hipoteza','odchylenie lub brak danych'),
          ('Decyzja',evaluate(x)[1]),('Weryfikacja','porównaj odczyt zwrotny'),
          ('Jakość','sprawdź świeżość i braki')]):
            add(5 if j<4 else 6,'WWW.L'+str(j)+' '+name,meaning,
                f'Wersja 1 • #{k} • {t} • wejście '+('telemetry' if not j else 'L'+str(j-1))+
                '\nDowód wspólny • zmiana obserwacji wymaga ponownego przeliczenia zależności. Koszt całej projekcji w Stanie. Test • zmień tylko historię przy stałym HTTP. CPU pozostaw poza decyzją.')
        for v in ('A','B','C','D','E','-extra','-meta','-adapt','-cycle'):
            add(8,'Symulacja '+v,evaluate(x,v)[1],f'Ostatnie okno #{k} • brak wdrożenia do próby. Przeliczenie na tych samych wejściach.')
    for mode in ('-extra','-meta','-adapt','-cycle'):
        if not rows:break
        diff=sum(evaluate(q)[0]!=evaluate(q,mode)[0] for _,_,q in rows)
        add(8,'Wpływ '+mode,f'{diff}/{len(rows)} zmian decyzji','Porównanie tych samych operacji. Zmiana decyzji nie przesądza o jej poprawności.')
    add(8,'Propozycja • kolejka','Brak niezależnego dowodu',
        'Czy odczyt jest opóźniony? Połącz czas utworzenia i odbioru po ID. Koszt jednego znacznika na zapis. Możliwy przyrost o jeden kanał. Zmiana zegara może dać fałszywy wynik. Sprawdź na kontrolowanym opóźnieniu, wycofaj powiązanie przy niezgodnych zegarach.')
    add(9,'Kontrola syntetyczna','20 scenariuszy','Arbiter czyta etykiety po zamrożeniu. Wyniki nie opisują ruchu użytkownika.')
    for file in sorted(folder.glob('trial-*/result.json'),reverse=True)[:10]:
        r=json.loads(file.read_text())
        if any(hashlib.sha256((file.parent/f).read_bytes()).hexdigest()!=r['hashes'].get(f) for f in ('input','sealed','frozen')):
            add(9,file.parent.name,'Niespójność danych','Pominięto wyniki zmienionego zestawu.')
            continue
        add(9,file.parent.name,'WYNIK ZAMROŻONY',str(r['hashes']))
        for m,c in r['metrics'].items():
            add(10,file.parent.name+' / '+m,'TP '+str(c['tp'])+' • FN '+str(c['fn']),json.dumps(c)+'\nOceny modeli syntetyczne.')
    return dict(address=state.get('address','') if live else '',status=status,tabs=tabs,
                alerts=len(result['alerts']),hunter=len(result['hunter']))

if __name__=='__main__':
    print(json.dumps(snapshot(Path(sys.argv[1]))))
