"""Independent, foreground worksheet. Not part of MOON's engine or model input.

Windows receives only three informational application events, one per
completed file operation, carrying the same random worksheet reference.
No role, account, typed value, document content or result is sent to the log.
"""
from pathlib import Path
import csv
import ctypes as ct
from ctypes import wintypes as w
from contextlib import closing
from datetime import datetime
import hashlib
import json
import os
import re
import secrets
import sqlite3
import sys
import time
from xml.etree import ElementTree as ET

PROVIDER='MOON-Worksheet-QA'
EVENTS=(6101,6102,6103)
NAMES=('Utworzono arkusz','Zapisano wynik','Odczytano i porównano')
HERE=Path(__file__).resolve().parent
TOKEN=re.compile('[0-9a-f]{32}')
RUN=re.compile('[0-9]{8}T[0-9]{12}Z')
# This constant is bound to the exact candidate by the private packaging step.
PIN=None
# Optional binding for a UI-only upgrade. Set privately only after verifying
# both manifests, all engine files and the one already running observer.
CONTINUING_OBSERVER=None


def observer_binding(pin,run,observer):
    fields=[pin,run,observer['session'],observer['build'],observer['commit'],
            observer['manifest'],observer['monitor_sha256']]
    return hashlib.sha256(json.dumps(fields,separators=(',',':')).encode()).hexdigest().upper()


def observer_id(meta,run,observer):
    if observer.get('commit')==meta['source_commit'] and observer.get('manifest','').upper()==PIN:
        return PIN,observer.get('session')
    require(CONTINUING_OBSERVER and observer.get('build')=='16.0.1.0' and
            observer.get('monitor_sha256')==meta['engine']['monitor3.py'] and
            observer_binding(PIN,run,observer)==CONTINUING_OBSERVER,
            'Brak powiązania próbki z wersją pilota.')
    return CONTINUING_OBSERVER,observer['session']


def require(condition,message):
    if not condition:raise ValueError(message)


def native(lib,name,types,out):
    fn=getattr(lib,name)
    fn.argtypes=types
    fn.restype=out
    return fn


def emit(event,ref):
    require(event in EVENTS and TOKEN.fullmatch(ref),'Błędne oznaczenie operacji.')
    api=ct.WinDLL('advapi32',use_last_error=True)
    register=native(api,'RegisterEventSourceW',[w.LPCWSTR,w.LPCWSTR],w.HANDLE)
    close=native(api,'DeregisterEventSource',[w.HANDLE],w.BOOL)
    report=native(api,'ReportEventW',[w.HANDLE,w.WORD,w.WORD,w.DWORD,w.LPVOID,w.WORD,
                                       w.DWORD,ct.POINTER(w.LPCWSTR),w.LPVOID],w.BOOL)
    src=register(None,PROVIDER)
    if not src:raise ct.WinError(ct.get_last_error())
    try:
        # EVENTLOG_INFORMATION_TYPE. Do not register a permanent source.
        if not report(src,4,0,event,None,1,0,(w.LPCWSTR*1)(ref),None):
            raise ct.WinError(ct.get_last_error())
    finally:close(src)


def observed(ref,after):
    """Read back only entries of this external worksheet generator."""
    require(TOKEN.fullmatch(ref) and type(after) is int and after>=0,'Błędny kursor.')
    api=ct.WinDLL('wevtapi',use_last_error=True)
    query=native(api,'EvtQuery',[w.HANDLE,w.LPCWSTR,w.LPCWSTR,w.DWORD],w.HANDLE)
    close=native(api,'EvtClose',[w.HANDLE],w.BOOL)
    ptr=ct.POINTER(w.DWORD)
    step=native(api,'EvtNext',[w.HANDLE,w.DWORD,ct.POINTER(w.HANDLE),w.DWORD,w.DWORD,ptr],w.BOOL)
    render=native(api,'EvtRender',[w.HANDLE,w.HANDLE,w.DWORD,w.DWORD,w.LPVOID,ptr,ptr],w.BOOL)
    xpath="*[System[Provider[@Name='%s'] and EventRecordID > %d]]"%(PROVIDER,after)
    cursor=query(None,'Application',xpath,1)
    if not cursor:raise ct.WinError(ct.get_last_error())
    rows=[]
    try:
        for _ in range(1024):
            n=w.DWORD()
            handle=w.HANDLE()
            if not step(cursor,1,ct.byref(handle),3000,0,ct.byref(n)):
                err=ct.get_last_error()
                if err==259:return rows
                raise ct.WinError(err)
            try:
                used,count=w.DWORD(),w.DWORD()
                buf=ct.create_unicode_buffer(16384)
                if not render(None,handle,1,ct.sizeof(buf),buf,ct.byref(used),ct.byref(count)):
                    raise ct.WinError(ct.get_last_error())
                node=ET.fromstring(buf.value)
                if ref not in [x.text for x in node.findall('./{*}EventData/{*}Data')]:continue
                meta=node.find('{*}System')
                require(meta.findtext('{*}Channel')=='Application' and
                        meta.find('{*}Provider').get('Name')==PROVIDER,'Inne źródło śladu.')
                rows.append(tuple(int(meta.findtext('{*}'+k)) for k in ('EventRecordID','EventID','Level')))
            finally:close(handle)
        raise ValueError('Przekroczono limit odczytu. Brak rozstrzygnięcia.')
    finally:close(cursor)


def exact(path):
    require(path.resolve(strict=True)==path and not path.is_symlink(),'Niejednoznaczna ścieżka.')
    return path


def file_hash(path):
    return hashlib.sha256(exact(path).read_bytes()).hexdigest().upper()


def sheet(folder,ref,ask,notify=emit):
    require(TOKEN.fullmatch(ref),'Błędna referencja.')
    exact(folder)
    data=[['Pozycja','Sztuki','Cena'],['A','3','12'],['B','2','7']]
    def save(name,rows):
        with (folder/name).open('x',encoding='utf-8-sig',newline='') as stream:
            csv.writer(stream,delimiter=';').writerows(rows)
            stream.flush()
            os.fsync(stream.fileno())
    def read(name):
        with exact(folder/name).open('r',encoding='utf-8-sig',newline='') as stream:
            return list(csv.reader(stream,delimiter=';'))
    save('zamowienie.csv',data)
    checked=read('zamowienie.csv')
    require(checked==data,'Brak potwierdzenia zamówienia.')
    notify(6101,ref)
    answer=ask(checked[1:])
    require(type(answer) is str and re.fullmatch('[0-9]{1,5}',answer),'Przerwano. Oczekiwano liczby całkowitej.')
    require(read('zamowienie.csv')==data,'Dane zmieniono w trakcie pracy.')
    output=data+[['Suma','',str(int(answer))]]
    save('rozliczenie.csv',output)
    notify(6102,ref)
    result=read('rozliczenie.csv')
    require(result==output,'Błąd odczytu zwrotnego.')
    correct=int(result[-1][2])==sum(int(x[1])*int(x[2]) for x in result[1:-1])
    notify(6103,ref)
    return correct


def valid(c):
    try:
        return (c['ok'] is True and c['gap'] is False and c['more'] is False
                and type(c['count']) is int and 0<=c['count']<=4096
                and type(c['to']) is int and c['to']>=0
                and all(type(n) is int and n>0 for n in c['groups'].values())
                and sum(c['groups'].values())==c['count'])
    except (TypeError,KeyError,AttributeError):return False


def reconcile(windows,entries):
    """Report only support in an interval. An aggregate cannot prove authorship."""
    require(windows and valid(windows[0][1]),'Brak pełnego pomiaru początkowego.')
    previous=windows[0]
    matches={}
    require(len(entries)<=3 and [e[1] for e in entries]==list(EVENTS[:len(entries)]) and
            all(e[2]==4 for e in entries) and
            all(a[0]<b[0] for a,b in zip(entries,entries[1:])) and
            all(e[0]>previous[1]['to'] for e in entries),'Kolizja, zmiana kursora lub niepełny zapis Windows.')
    for current in windows[1:]:
        before,old=previous
        i,c=current
        if i!=before+1 or not valid(c) or c['to']<old['to']:
            return matches,'Luka lub zmiana ciągłości. Sprawdź kanał Application.'
        for rid,event,level in entries:
            if old['to']<rid<=c['to']:
                count=c['groups'].get(str(event)+'/'+str(level),0)
                if count!=1:return matches,'Brak grupy lub zbieżny identyfikator. Brak rozstrzygnięcia.'
                matches[event]=i+1
        if len(matches)==3:return matches,'Potwierdzono zgodność przedziałów i trzech liczników.'
        previous=current
    return matches,'Oczekiwanie na zdarzenia i zakończenie kolejnego odczytu.'


def snapshot(base,anchor=None):
    """The application directory is fixed, never supplied by a receipt or operator."""
    spec=exact(base/'build-manifest.json')
    meta=json.loads(spec.read_text('utf-8-sig'))
    require(PIN and PIN==file_hash(spec) and meta['ui_version']=='16.0.6.0' and meta['dirty'] is False
            and file_hash(base/'MOON-LOS.exe')==meta['exe_sha256'],'Inny pakiet niż przygotowany do próby.')
    runs=base/'runs'
    if anchor is None:
        require(not (base/'STOP').exists() and (runs/'last.txt').is_file(),
                'Najpierw uruchom pomiar w Łosiu i zaczekaj na pierwszy pełny odczyt Application.')
        run=exact(runs/'last.txt').read_text('utf-8-sig').strip()
    else:run=anchor['run']
    require(RUN.fullmatch(run),'Nierozpoznana próba.')
    folder=exact(runs/run)
    dbf=exact(folder/'data.sqlite')
    if anchor is None:
        report=json.loads(exact(folder/'report.json').read_text('utf-8-sig'))
        require(report['status']=='running' and 0<=time.time()-datetime.fromisoformat(report['updated']).timestamp()<=125,
                'Raport nie jest bieżący.')
    with closing(sqlite3.connect(dbf.as_uri()+'?mode=ro',uri=True,timeout=1)) as db:
        db.execute('pragma query_only=ON')
        db.execute('begin')
        for table,fields in (('cycles','i channels utc answer'),('config','id start deadline'),('actions','i decision')):
            require(set(fields.split())<={r[1] for r in db.execute('pragma table_info('+table+')')},'Nieznany schemat.')
        start,deadline=db.execute('select start,deadline from config where id=1').fetchone()
        i=db.execute('select max(i) from cycles').fetchone()[0] if not anchor else anchor['i']
        require(type(i) is int and i>=0,'Brak pomiaru.')
        rows=db.execute('select i,utc,channels,answer is not null,decision from cycles left join actions using(i) '
                        'where i>=? order by i limit 301',(i,)).fetchall()
        db.rollback()
    require(rows and rows[0][0]==i and rows[0][3] and rows[0][4] in ('HOLD','ALLOW'),
            'Okno w toku. Spróbuj po zakończeniu oceny.')
    history=[]
    identity=None
    for number,utc,raw,answered,decision in rows:
        channels=json.loads(raw)
        observer=channels[0].get('observer',{})
        observed_by=observer_id(meta,run,observer)
        if identity is None:identity=observed_by
        require(identity==observed_by,'Zmiana sesji pomiaru podczas zadania.')
        if not answered or not decision:break
        history.append((number,channels[1]))
    a=history[0][1]
    require(valid(a),'Początkowy odczyt Application jest niepełny.')
    control=dict(run=run,start=start,i=i,cursor=a['to'],origin=hashlib.sha256(rows[0][2].encode()).hexdigest())
    if anchor is None:
        require((deadline is None or start<=time.time()<deadline) and 0<=time.time()-datetime.fromisoformat(rows[0][1]).timestamp()<=125
                and run==exact(runs/'last.txt').read_text('utf-8-sig').strip() and not (base/'STOP').exists(),
                'Brak świeżej, aktywnej próby.')
    else:require(control==anchor,'Nie zgadza się próba lub zapis początkowy.')
    return control,history


def ask(rows):
    print('\nPodlicz wartość zamówienia. Dla każdej pozycji pomnóż liczbę sztuk przez cenę, potem dodaj wyniki.\n')
    for item,n,price in rows:print('   ',item,'   ',n,'szt. po',price,'zł')
    return input('\nWpisz sumę w złotych bez groszy i naciśnij Enter  ').strip()


def status(base,folder):
    ref=folder.name
    require(TOKEN.fullmatch(ref),'Błędny identyfikator arkusza.')
    marker=json.loads(exact(folder/'poczatek.json').read_text('utf-8'))
    _,history=snapshot(base,marker)
    events=observed(ref,marker['cursor'])
    matches,msg=reconcile(history,events)
    print('\nWindows Application   ',len(events),'/ 3     ŁOŚ   ',len(matches),'/ 3')
    for event,name in zip(EVENTS,NAMES):
        print('  ',name,'  ',('#'+str(matches[event])) if event in matches else 'brak potwierdzenia')
    print(msg)
    print('W Łosiu sprawdź te okna w Alertach i Zero-Day Hunter. Sam odczyt nie rozpoznaje osoby ani AI.')
    return len(matches)


def main():
    require(PIN and os.name=='nt','Wymagany jest prywatny pakiet Windows.')
    base=exact(HERE.parent/'dist')
    folder=HERE/'arkusze'
    if sys.argv[1:]==['--wynik']:
        require(folder.is_dir(),'Nie rozpoczęto zadania.')
        items=sorted([d for d in exact(folder).iterdir() if TOKEN.fullmatch(d.name) and (d/'poczatek.json').is_file()],
                     key=lambda d: d.stat().st_ctime_ns,reverse=True)
        require(items,'Brak zapisów próby.')
        for d in items[:10]:
            print('\nArkusz',d.name[:8])
            try:status(base,exact(d))
            except (OSError,ValueError,TypeError,KeyError,sqlite3.Error) as ex:print('Nieustalone.',ex)
        return
    require(len(sys.argv)==1,'Nieznane parametry.')
    ctrl,_=snapshot(base)
    print('Ćwiczenie z arkuszem  •  MOON ŁOŚ 16.0.6 DEV\nOkno początkowe  #'+str(ctrl['i']+1))
    print('Po rozpoczęciu powstaną dwa przykładowe pliki CSV i trzy informacyjne zdarzenia Application.')
    if input('Naciśnij Enter, żeby zacząć, lub wpisz X, żeby anulować.  ').strip():return
    ctrl,_=snapshot(base)
    folder.mkdir(exist_ok=True)
    exact(folder)
    ref=secrets.token_hex(16)
    d=folder/ref
    d.mkdir()
    with (d/'poczatek.json').open('x',encoding='utf-8') as f:json.dump(ctrl,f)
    good=sheet(d,ref,ask)
    print('Zapis i odczyt działają. Suma', 'zgodna.' if good else 'niezgodna.')
    print('Arkusz',ref[:8],'. Zaczekaj na następny pomiar i użyj skrótu „03 Wynik arkusza”.')
    status(base,d)


if __name__=='__main__':
    try:main()
    except (KeyboardInterrupt,EOFError):print('Przerwano zadanie. Zachowano wszystkie ukończone etapy.')
    except Exception as ex:print('Nie udało się potwierdzić próby.',ex)
    try:input('\nEnter zamyka okno.  ')
    except (KeyboardInterrupt,EOFError):pass
