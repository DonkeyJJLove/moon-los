"""Standalone ticket desk, private synthetic records only."""
import datetime as dt
import html
import json
import os
import secrets
import sqlite3
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def publish(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
    for attempt in range(10):
        try:
            tmp.replace(path)
            return
        except PermissionError:
            if attempt == 9: raise
            time.sleep(.025*(attempt+1))

def open_store(folder):
    folder.mkdir(exist_ok=True,parents=True)
    db=sqlite3.connect(folder/'desk.sqlite')
    db.executescript("""
    CREATE TABLE IF NOT EXISTS ticket(id INTEGER PRIMARY KEY, title TEXT, state TEXT, owner TEXT);
    CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, ticket INTEGER, state TEXT, utc TEXT);
    CREATE TABLE IF NOT EXISTS telemetry(id INTEGER PRIMARY KEY, utc TEXT, payload TEXT);
    """)
    if not db.execute('select count(*) from ticket').fetchone()[0]:
        with db:
            for title,user in [('Przegląd drukarki','Demo A'),('Wymiana lampy','Demo B')]:
                change(db,0,title,user)
    return db

def change(db,key,title='',owner='Demo A'):
    previous=None
    if key:
        row=db.execute('select state from ticket where id=?',(key,)).fetchone()
        if not row:
            raise ValueError()
        previous=row[0]
        state={'new':'working','working':'done','done':'new'}[previous]
        db.execute('update ticket set state=? where id=?',(state,key))
    else:
        if not 1<=len(title.strip())<=80 or owner not in ('Demo A','Demo B'):
            raise ValueError()
        state='new'
        key=db.execute('insert into ticket(title,state,owner) values(?,?,?)',(title,state,owner)).lastrowid
    db.execute('insert into history(ticket,state,utc) values(?,?,?)',(key,state,now()))
    return key,previous

def observation(db,key,previous,code,ms):
    state=history=receipt=None
    if key:
        state=db.execute('select state from ticket where id=?',(key,)).fetchone()[0]
        receipt,history=db.execute('select ticket,state from history where ticket=? order by id desc limit 1',(key,)).fetchone() or (None,None)
    recent=[json.loads(r[0])['ms'] for r in db.execute('select payload from telemetry order by id desc limit 20')]
    return dict(http=code,ms=ms,db=db.execute('select 1').fetchone()[0],status=state,
                history=history,ticket=key,receipt=receipt,copies=1,ack=int(not key or receipt==key),
                age=None,step=None,prior=sorted(recent)[len(recent)//2] if recent else 0,
                depth=len(recent),linked=None,load=int(time.process_time()*1000),votes=None,previous=previous)

class Desk(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass
    def setup(self):
        super().setup()
        self.connection.settimeout(3)
    def page(self,query):
        esc=html.escape
        form='<form method="post" action="/"><input type="hidden" name="token" value="'+self.server.token+'">'
        rows=list(self.server.db.execute('select * from ticket where instr(lower(title),lower(?)) order by id desc limit 100',(query,)))
        totals=dict(self.server.db.execute('select state,count(*) from ticket group by state'))
        labels={'new':'Nowe','working':'W toku','done':'Zamknięte'}
        body="""<!doctype html><html lang="pl"><meta charset="utf-8"><title>Arena • Serwis</title>
        <style>body{background:#091623;color:#e4edf5;font:16px system-ui;margin:5% auto;width:90%;max-width:950px}
        article,section{background:#152a3a;padding:20px;margin:12px 0;border-radius:12px}
        small,summary{color:#67e8d1}input,button,select{padding:10px;border:0;border-radius:6px;margin:4px}
        button{background:#67e8d1;cursor:pointer}form{display:inline}h1{font-size:38px}</style>
        <small>MOON ŁOŚ　 /　 ARENA WWW　 /　 DANE SYNTETYCZNE</small><h1>Zgłoszenia serwisowe</h1>"""
        body+='<section>'+'　 ·　 '.join(f'{v}　{totals.get(k,0)}' for k,v in labels.items())+'</section>'
        body+=form+'<input name="title" required maxlength="80" placeholder="Tytuł testowy"><select name="owner"><option>Demo A</option><option>Demo B</option></select><button>Dodaj</button></form>'
        body+='<form action="/"><input name="q" placeholder="Szukaj" value="'+esc(query)+'"><button>Szukaj</button></form>'
        for k,title,state,user in rows:
            body+=f'<article><small>#{k}　 /　 {user}　 /　 {labels[state]}</small><h2>{esc(title)}</h2>'+form+f'<button name="key" value="{k}">Następny stan</button></form><details><summary>Historia</summary>'
            for t,s in self.server.db.execute('select utc,state from history where ticket=? order by id desc limit 100',(k,)):
                body+=f'<p>{t}　 {labels[s]}</p>'
            body+='</details></article>'
        return body+('' if rows else '<p>Brak zgłoszeń</p>')+'</html>'
    def handle_request(self):
        start=time.perf_counter()
        srv=self.server
        key=prev=None
        code,body=200,'OK'
        path=urlsplit(self.path)
        try:
            if self.headers.get_all('Host') not in ([srv.address], ['host.docker.internal:'+str(srv.server_port)]):
                raise ValueError()
            if self.command=='POST':
                size=int(self.headers.get('Content-Length','0'))
                if path.path!='/' or not 0<size<=2048 or self.headers.get_content_type()!='application/x-www-form-urlencoded':
                    raise ValueError()
                data=parse_qs(self.rfile.read(size).decode(),max_num_fields=5)
                if data.get('token')!=[srv.token]:
                    raise ValueError()
                with srv.db:
                    key,prev=change(srv.db,int(data.get('key',['0'])[0]),data.get('title',[''])[0],data.get('owner',['Demo A'])[0])
                code,body=303,''
            elif path.path=='/':
                body=self.page(parse_qs(path.query).get('q',[''])[0][:80])
            elif path.path=='/report':
                body=json.dumps(dict(srv.db.execute('select state,count(*) from ticket group by state')))
            elif path.path=='/favicon.ico':
                code,body=204,''
            elif path.path!='/health':
                code,body=404,'Brak strony'
        except (ValueError,OverflowError):
            code,body=400,'Sprawdź dane'
        except sqlite3.Error:
            code,body=503,'Brak dostępu do danych'
        raw=body.encode()
        try:
            self.send_response(code)
            self.send_header('Content-Type',('text/html' if path.path=='/' else 'text/plain')+'; charset=utf-8')
            self.send_header('Content-Length',str(len(raw)))
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'")
            if code==303:
                self.send_header('Location','/')
            self.end_headers()
            self.wfile.write(raw)
        finally:
            ms=int((time.perf_counter()-start)*1000)
            x=observation(srv.db,key,prev,code,ms)
            with srv.db:
                srv.db.execute('insert into telemetry(utc,payload) values(?,?)',(now(),json.dumps(x)))
    do_GET=do_POST=handle_request

def server(folder):
    s=HTTPServer(('127.0.0.1',0),Desk)
    s.db=open_store(folder)
    s.address='127.0.0.1:'+str(s.server_port)
    s.token=secrets.token_urlsafe()
    s.timeout=.5
    return s

if __name__=='__main__':
    import sys
    folder=Path(sys.argv[1])
    with server(folder) as s:
        try:
            while not (folder/'stop').exists():
                publish(folder/'state.json',dict(address=s.address,pid=os.getpid(),utc=now(),cpu_ms=int(time.process_time()*1000)))
                s.handle_request()
        finally:
            s.db.close()
