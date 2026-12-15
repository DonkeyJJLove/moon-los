"""Pure WWW projection. No access to the controller, scenario, or reference labels."""
import json
import sys

FIELDS = ('http','ms','db','status','history','ticket','receipt','copies',
          'ack','age','step','prior','depth','linked','load','votes','previous')
VARIANTS = ('A','B','C','D','E','F','-extra','-meta','-adapt','-AI','-cycle')
ALLOWED = {'new':'working','working':'done','done':'new'}
REASONS = {
    'http':'Nieprawidłowa odpowiedź HTTP', 'slow':'Opóźniona odpowiedź',
    'db':'Brak gotowości bazy', 'status':'Stan różni się od historii',
    'ticket':'Potwierdzenie innego obiektu', 'copies':'Powtórzony zapis',
    'ack':'Brak potwierdzenia zapisu', 'gap':'Brak wspólnego dowodu',
    'clock':'Przerwa pomiaru', 'map':'Brak drogi do wyniku',
    'cycle':'Przejście poza cyklem', 'split':'Rozbieżność ocen',
    'votes':'Obie oceny różnią się od reguły', 'short':'Brak podstawy porównania',
    'model':'Niepełna para ocen', 'ok':'Warunki spełnione'}
def validate(x):
    if set(x)!=set(FIELDS) or any(type(v) not in (int,type(None)) for k,v in x.items()
                                  if k not in ('status','history','previous','votes')):
        raise ValueError('schema')
    if any(x[k] not in (*ALLOWED,None) for k in ('status','history','previous')):
        raise ValueError('state')
    if x['votes'] is not None and (type(x['votes'])!=list or len(x['votes'])!=2 or
            any(type(v)!=int or v not in (0,1) for v in x['votes'])):
        raise ValueError('votes')

def evaluate(x, mode='E'):
    # 1 = requires review, 0 = no indication, -1 = insufficient evidence
    if mode not in VARIANTS:
        raise ValueError(mode)
    if mode=='A':
        return (1,'copies') if x['copies']>1 else (0,'ok')
    cause='ok'
    if x['http']>=400:
        cause='http'
    elif x['ms']>=1000:
        cause='slow'
    elif mode!='-extra' and x['db']==0:
        cause='db'
    elif mode!='B':
        if x['copies']>1:
            cause='copies'
        elif x['ack']==0:
            cause='ack'
        elif x['ticket']!=x['receipt']:
            cause='ticket'
        elif mode!='-extra' and x['history'] and x['status']!=x['history']:
            cause='status'
        elif mode not in ('C','-meta'):
            if x['age'] is None or (x['ticket'] and mode!='-extra' and not x['history']):
                return -1,'gap'
            if x['age']>90 or x['step']<=0 or x['step']>90:
                cause='clock'
            elif not x['linked']:
                cause='map'
            elif x['depth']<3:
                return -1,'short'
            elif mode!='-adapt' and x['ms']>max(250,6*x['prior']):
                cause='slow'
        if cause=='ok' and mode not in ('C','D','-cycle') and x['previous']:
            if ALLOWED[x['previous']]!=x['status']:
                cause='cycle'
    if mode=='F':
        v=x['votes']
        if v is None:
            return -1,'model'
        if v[0]!=v[1]:
            return 1,'split'
        if v[0]!=int(cause!='ok'):
            return 1,'votes'
    return int(cause!='ok'),cause

def project(rows):
    out=[]
    for i,(key,utc,x) in enumerate(rows):
        validate(x)
        decision,why=evaluate(x)
        out.append(dict(id=key,utc=utc,decision=decision,reason=REASONS[why],rule=why,
                        evidence=x,before=rows[i-1][0] if i else None,
                        after=rows[i+1][0] if i+1<len(rows) else None))
    return dict(events=out,alerts=[r for r in out if r['decision']==1],
                hunter=[r for r in out if r['decision']!=0])

if __name__=='__main__':
    import time,math
    from array import array
    measured=len(sys.argv)>1 and sys.argv[1]=='measure'
    timing={m:array('I') for m in VARIANTS}
    start=time.process_time()
    for line in sys.stdin:
        x=json.loads(line)
        validate(x)
        results=[]
        for m in VARIANTS:
            t=time.perf_counter_ns()
            results.append(evaluate(x,m))
            if measured:timing[m].append(time.perf_counter_ns()-t)
        print(json.dumps(results,separators=(',',':')))
    if measured:
        report={'cpu_s':time.process_time()-start}
        for m,a in timing.items():
            ordered=sorted(a)
            report[m]=[ordered[math.ceil(q*len(a))-1]/1e6 for q in (.5,.95,.99)]
        if sys.platform!='win32':
            import resource
            report['rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        print(json.dumps(report),file=sys.stderr)
