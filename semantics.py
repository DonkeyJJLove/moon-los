"""Read-only semantic replay. A projection is not an actuator or external attribution."""
from collections import deque
from hashlib import sha256
from itertools import combinations
import json
import re

NAMES = ('System', 'Application', 'Defender', 'Security')
CALL = re.compile(r'[0-9a-f]{32}')
GROUP = re.compile(r'[0-9]{1,6}/[0-9]{1,3}')
MAX_TYPES = 128
KINDS = {'summary':'podsumowanie', 'review':'do oceny', 'hold':'bez wpisu',
         'missing':'nieustalony'}


def groups(row):
    """Four channels. None denotes unavailable. Positive keys never contain raw log text."""
    if type(row) is not list or len(row) != 4:
        raise ValueError('channels')
    keys = set()
    counts = []
    for j, c in enumerate(row):
        if not isinstance(c, dict) or any(type(c.get(k)) is not bool for k in ('ok','gap','more')):
            raise ValueError('quality')
        if not c['ok'] or c['gap'] or c['more']:
            counts.append(None)
            continue
        g = c['groups']
        if (type(g) is not dict or type(c['count']) is not int or not 0 <= c['count'] <= 4096
                or any(not GROUP.fullmatch(k) or type(v) is not int or v <= 0 for k,v in g.items())
                or sum(g.values()) != c['count']):
            raise ValueError('invalid group')
        counts.append(c['count'])
        keys.update((j, k) for k in g)
    return tuple(counts), frozenset(keys)


def expected(i, channels, host, answers, rev, mask):
    """Retrospective prediction before revealing the ledger, without the proposal field."""
    import monitor3, scope3, advice3
    if type(rev) is not int or rev < 1 or type(mask) is not int or not 0 <= mask <= 31:
        return 'missing', 'brak rewizji lub maski'
    actual = monitor3.signals(channels)
    if actual != host or any(type(host[k]) is not type(v) for k,v in actual.items()):
        return 'missing', 'rozbieżny sygnał wejściowy'
    ref = monitor3.priority(actual)
    first, other = (('Bielik','GPT-OSS') if i % 2 == 0 else ('GPT-OSS','Bielik'))
    for role in (first, other):
        a = answers.get(role)
        if not isinstance(a,dict) or not monitor3.valid_vote(a.get('host')):
            return 'hold', 'brak poprawnego głosu'
        if a.get('model') != scope3.MODELS[role]:
            return 'hold', 'inny identyfikator'
        if a['host'] != ref:
            return 'hold', 'rozbieżne oceny'
        if a.get('protocol') not in ('ordered-v2',None):
            return 'missing', 'nieznany protokół'
        if a.get('protocol') == 'ordered-v2':
            idx = a.get('host_row')
            if type(idx) is not int or idx != {0:0,3:1,2:2,1:3,-1:4}[ref]:
                return 'missing', 'rozbieżny numer wiersza'
    kind = 'review' if ref else 'summary'
    if scope3.restrict(mask,first,kind,actual['gap'],answers):
        return 'hold', 'poza zakresem'
    if kind == 'summary':
        c = channels[0]
        if (any(c.get('profiles',{}).get(k) is not True for k in ('Domain','Private','Public'))
                or any(c.get('protection',{}).get(k) is not True for k in advice3.HEALTH)
                or any(k.split('/')[0] in ('1118','5001') for k in channels[2]['groups'])):
            return 'hold', 'brak warunku dla podsumowania'
    return kind, 'para ocen i reguła'


def check_trace(i, t, raw, h, a, rev, mask, action, receipt):
    """Validate a complete joined operation in a single run, never an actor of OS events."""
    return _check_trace(i,t,raw,h,a,rev,mask,action,receipt,*map(json.loads,(raw,h,a)))


def _check_trace(i,t,raw,h,a,rev,mask,action,receipt,channels,host,answers):
    import monitor3
    counts, tokens = groups(channels)
    goal, reason = expected(i,channels,host,answers,rev,mask)
    agent, checker = (('Bielik','GPT-OSS') if i%2 == 0 else ('GPT-OSS','Bielik'))
    digest = sha256(json.dumps((t,raw,h,a)).encode()).hexdigest()
    result = dict(state='missing', target=goal, reason=reason, external=None, roles=None,
                  policy=rev, effect=None, activity=sum(n for n in counts if n is not None),
                  incomplete=counts.count(None), linked=False)
    if action is None:
        result.update(reason='brak decyzji' if receipt is None else 'osierocony wpis',
                      state='missing' if receipt is None else 'conflict')
        return result
    decision, proposal, name, checked, cycle_hash, why = action
    vote = answers.get(agent,{}).get('host')
    suggested = ('review' if vote else 'summary') if monitor3.valid_vote(vote) else 'none'
    faults = []
    if cycle_hash != digest: faults.append('skrót cyklu')
    if (name, checked) != (agent, checker): faults.append('role')
    if proposal != suggested: faults.append('propozycja')
    if decision == 'ALLOW':
        if proposal not in ('review','summary') or receipt != (proposal,digest) or why != '':
            faults.append('pokwitowanie')
        if goal not in ('missing',proposal): faults.append('brak podstawy ALLOW')
    elif decision == 'HOLD':
        if receipt is not None or not isinstance(why,str) or not why.strip(): faults.append('ślad HOLD')
        if goal in ('summary','review'): faults.append('nieodtworzony HOLD')
    else:
        faults.append('rodzaj decyzji')
    if faults:
        result.update(state='conflict', reason=', '.join(faults))
    elif goal != 'missing':
        result.update(state='hold' if decision=='HOLD' else 'linked',
                      effect=goal, roles=[agent,checker], linked=decision=='ALLOW')
    return result


def usage_record(i,channels,answers,stored,start,at_ns):
    """A local record of the two evaluations examined in this transaction."""
    import math
    observer=channels[0]['observer']
    if (observer.get('usage')!='U1' or type(start) not in (int,float) or not math.isfinite(start)
            or type(at_ns) is not int or at_ns<=0 or not CALL.fullmatch(observer['session'])):
        raise ValueError('usage')
    calls=[answers[name]['call'] for name in (stored[3],stored[5])]
    if calls[0]==calls[1] or not all(map(CALL.fullmatch,calls)):
        raise ValueError('usage identity')
    payload=['U1',float(start),observer['session'],i,stored,calls,at_ns]
    return (i,*calls,at_ns,sha256(json.dumps(payload).encode()).hexdigest())


def verified_consumption(row,expected_hash):
    """Decode only the independent reader's own snapshot once, without reuse across rows."""
    if not row or row[11]!=expected_hash:
        raise ValueError('unconfirmed consumption')
    channels,host,answers=map(json.loads,row[2:5])
    if _usage_state(row[:15],row[15:20],row[20],channels,answers)!='consistent':
        raise ValueError('unconfirmed consumption')
    note=row[13:15] if row[13] is not None or row[14] is not None else None
    trace=_check_trace(*row[:7],row[7:13],note,channels,host,answers)
    if trace['state'] not in ('linked','hold'):
        raise ValueError('unconfirmed decision')
    return trace['state']


def usage_state(row,stored,start):
    return _usage_state(row,stored,start,json.loads(row[2]),json.loads(row[4]))


def _usage_state(row,stored,start,channels,answers):
    i,t,raw,h,a,rev,mask,decision,proposal,name,checked,cycle_hash,why,kind,note=row
    if channels[0].get('observer',{}).get('usage')!='U1':
        return 'legacy' if stored is None else 'conflict'
    if stored is None:
        return 'absent'
    try:
        action=(cycle_hash,decision,why,name,proposal,checked,rev,mask)
        if usage_record(i,channels,answers,action,start,stored[3])!=stored:
            return 'conflict'
        for role in (name,checked):
            r=answers[role]
            b,e=r['began_ns'],r['returned_ns']
            if type(b) is not int or type(e) is not int or not 0<b<=e<=stored[3]:
                return 'clock'
        return 'consistent'
    except (ValueError,TypeError,KeyError,AttributeError,IndexError):
        return 'conflict'


def display_trace(x):
    labels={'linked':'spójny wpis','hold':'wstrzymano wpis',
            'missing':'brak potwierdzenia','conflict':'sprzeczny ślad'}
    lines=['Działanie w Łosiu  ·  J1  ·  '+labels[x['state']]]
    if x.get('roles'):
        lines.append('Propozycja  '+x['roles'][0]+'    /    Kontrola  '+x['roles'][1]+
                     '    /    Zasady  '+str(x['policy']))
    lines.append('Skutek w rejestrze  ·  '+KINDS[x.get('effect') or 'missing']+'  ·  '+x['reason'])
    status={'legacy':'brak śladu użycia w tym formacie','absent':'brak oczekiwanego śladu',
            'clock':'niespójny zegar','conflict':'sprzeczne powiązanie','consistent':'obie oceny powiązane z decyzją'}
    lines.append('U1  ·  '+status.get(x.get('usage'),'nie można ocenić')+'  ·  kontrola lokalna')
    lines.append('Wykonawca zdarzeń Windows  ·  nieustalony. Brak powiązania z operacją zewnętrzną.')
    return '\r\n'.join(lines)


def split(n):
    k = (2*n)//3
    return (1<<k)-1, ((1<<n)-1)^((1<<k)-1)


def hypotheses(hist):
    """Sparse bitmap screen. Current input and target cannot be supplied here."""
    n = len(hist)
    if n < 20:
        return [],'short'
    columns = {}
    for j,(_,_,tokens) in enumerate(hist):
        for key in tokens:
            columns[key] = columns.get(key,0) | (1<<j)
            if len(columns) > MAX_TYPES:
                return [],'limit'
    masks = split(n)
    out = []
    for ch in range(4):
        options = [k for k in columns if k[0] == ch]
        if not options:
            continue
        b = min(options,key=lambda k:(-columns[k].bit_count(),k))
        y = columns[b]
        rules = []
        for a,x in sorted(columns.items()):
            if a == b:
                continue
            support = []
            for part, minimum in zip(masks,(3,2)):
                m = (x&part).bit_count()
                correct = (x&y&part).bit_count()
                if (m < minimum or 5*correct < 4*m
                        or correct*part.bit_count() < 2*(y&part).bit_count()*m):
                    break
                support.append((correct,m))
            if len(support) == 2:
                rules.append((a,support))
        out.append((b,rules,y.bit_count(),n))
    return out, 'ready'


def masked(plan,visible,quality,previous):
    """No totals used. The quality mask is the only permitted channel-level input."""
    out = []
    for b,rules,k,n in plan:
        remaining = visible - {b}
        sources = [(a,s) for a,s in rules if a in remaining and quality[a[0]]]
        cross = [a for a,s in sources if a[0]!=b[0]]
        out.append(dict(target=b,sources=sources,cross=bool(cross),same=len(sources)>len(cross),
                        any=bool(sources),mode=2*k>n,last=b in previous,base=k,n=n,
                        available=quality[b[0]]))
    return out


def _loss(y, cells, fit, val):
    """Smoothed leaf risk. Unknown lags back off to a pooled estimate."""
    base = ((y&fit).bit_count()+.5)/(fit.bit_count()+1)
    pred,train,dev = base,0.,0.
    for cell,active in cells:
        f=cell&fit
        m=f.bit_count()
        k=(f&y).bit_count()
        p=(k+.5)/(m+1) if m>=3 else base
        train += k*(1-p)**2+(m-k)*p*p
        v=cell&val
        d=(v&y).bit_count()
        dev += d*(1-p)**2+(v.bit_count()-d)*p*p
        if active:
            pred=p
    return train,dev,pred


def _features(hist):
    n=len(hist)
    allbits=(1<<n)-1
    y=[0]*4
    rich=[0]*4
    groups_seen={}
    contiguous=0
    for j,(num,counts,tokens) in enumerate(hist):
        if j and hist[j-1][0]+1==num:
            contiguous |= 1<<j
        for c,x in enumerate(counts):
            if x: y[c]|=1<<j
            if x>1: rich[c]|=1<<j
        for t in tokens:
            groups_seen[t]=groups_seen.get(t,0)|(1<<j)
    features=[]
    def add(key,x,lag,valid,tail):
        bit=(x<<lag)&valid
        if min(bit.bit_count(), (valid^bit).bit_count())<3:
            return
        present=bool((x>>(n-lag))&1) if tail else None
        cells=[(bit,present is True),(valid^bit,present is False)]
        if valid!=allbits: cells.append((allbits^valid,False))
        features.append((key,cells))
    valid=allbits
    for lag in range(1,13):
        valid=(valid<<1)&contiguous
        tail=hist[-1][0]-hist[-lag][0]==lag-1
        for c in range(4):
            add(('lag',c,lag),y[c],lag,valid,tail)
    for c in range(4):
        add(('volume',c,1),rich[c],1,contiguous,True)
    for (c,g),bits in sorted(groups_seen.items()):
        add(('group',c,g),bits,1,contiguous,True)
    return y,features


def forecast(hist):
    """H4. Training, selection and scoring use disjoint time indices."""
    n=len(hist)
    if n<20:
        return None
    fit,val=split(n)
    labels,features=_features(hist)
    result=[]
    for y in labels:
        _,best,p=_loss(y,[(fit|val,True)],fit,val)
        picked=[]
        ranking=[]
        for j,(name,cells) in enumerate(features):
            train,dev,f=_loss(y,cells,fit,val)
            ranking.append((train,j))
            if dev < best-1e-12:
                picked,best,p=[name],dev,f
        for (_,j),(_,k) in combinations(sorted(ranking)[:4],2):
            left,a=features[j]
            right,b=features[k]
            cells=[(x&z,u and v) for x,u in a for z,v in b if x&z or (u and v)]
            _,dev,f=_loss(y,cells,fit,val)
            if dev < best-1e-12:
                picked,best,p=[left,right],dev,f
        result.append(dict(p=p,terms=picked))
    return result


def fit_groups(hist):
    """S2-G exact factorization; identical ties, group identity and history.

    Use one pair of leaf losses per distinct observation profile and target.
    Duplicated profiles share arithmetic but never a group/key.
    """
    if len(hist)<20:
        return None
    cols={}
    for j,(_,_,tokens) in enumerate(hist):
        for token in tokens:
            cols[token]=cols.get(token,0)|(1<<j)
            if len(cols)>24:
                return None
    fit,val=split(len(hist))
    nf,nv=fit.bit_count(),val.bit_count()
    items=sorted(cols.items())
    # Group identical observation profiles, not group identities.
    vectors=tuple(dict.fromkeys(cols.values()))
    counts={x:((x&fit).bit_count(),(x&val).bit_count()) for x in vectors}
    ranking={}
    for b,y in items:
        yf,yv=counts[y]
        p=(yf+.5)/(nf+1)
        loss=yv*(1-p)**2+(nv-yv)*p*p
        selected=(None,p,p,None)
        best_rounded=round(loss,12)
        # Reuse exact candidate loss for identical x vectors for the same y.
        candidates={}
        for a,x in items:
            if a==b:continue
            if x not in candidates:
                m,v=counts[x]
                k,d=((x&y&fit).bit_count(),(x&y&val).bit_count())
                yes=(k+.5)/(m+1) if m>=3 else p
                no=(yf-k+.5)/(nf-m+1) if nf-m>=3 else p
                alt=0.
                alt+=d*(1-yes)**2+(v-d)*yes*yes
                alt+=(yv-d)*(1-no)**2+(nv-v-yv+d)*no*no
                candidates[x]=round(alt,12),yes,no,[(k,m),(d,v)]
            rounded,yes,no,support=candidates[x]
            if rounded<best_rounded:
                selected=(a,yes,no,support.copy())
                best_rounded=rounded
        ranking[b]=selected
    return ranking

def reconstruct(ranking,keys):
    """No other inputs. Excludes totals, priority, decision, votes and target."""
    return {b:(yes if a in keys and a!=b else no)
            for b,(a,yes,no,support) in ranking.items()}


def contrast(ranking,keys,complete):
    if not complete:return dict(status='partial')
    if ranking is None:return dict(status='limit')
    masked=reconstruct(ranking,keys)
    guess={k for k,p in masked.items() if p>.5}
    present=keys & ranking.keys()
    details=[]
    for b in sorted(guess|present,key=lambda k:((k in guess)==(k in present),k)):
        if len(details)>=3:break
        a,_,_,support=ranking[b]
        state=('trafienie' if b in present else 'błędne wskazanie') if b in guess else 'pominięcie'
        evidence='częstość w historii'
        if a is not None:
            relation='ten sam odczyt' if a[0]==b[0] else 'dwa kanały'
            evidence=label(a)+(' obecna' if a in keys else ' nieobecna')+' · '+relation
            evidence+=' · razem przy obecnej przesłance {}/{} i {}/{}'.format(*support[0],*support[1])
        details.append(label(b)+'  ·  '+state+'  ·  '+evidence)
    return dict(status='ready',known=len(ranking),unseen=len(keys-set(ranking)),
                occurred=len(present),hits=len(guess&present),errors=len(guess-present),details=details)


def label(key):
    return NAMES[key[0]]+' '+key[1]


def show(r):
    if not r:
        return 'S1  ·  brak danych do porównania.'
    lines=['S1  ·  Odtworzenie grup  ·  wcześniejsze okna '+str(r['size'])]
    if not r['known']:
        lines.append('Brak identyfikatora sesji lub wersji. Wynik wyłącznie badawczy.')
    if r['status']=='limit':
        lines.append('Przekroczono limit grup. Pominięto obliczenie.')
    elif r['status']!='ready':
        lines.append('Brak podstawy porównania. Potrzeba 20 okien po kontroli wpisu.')
    else:
        lines.append('Kandydaci przed sprawdzeniem  ·  '+str(r['rules'])+
                     '    /    cele dostępne  '+str(sum(z['available'] for z in r['tests']))+
                     ' z '+str(len(r['tests'])))
        hits=0
        for z in r['tests']:
            for a,s in z['sources']:
                state=('brak pomiaru' if not z['available'] else
                       'zgodna' if z['seen'] else 'kontrprzykład')
                relation='wspólny odczyt' if a[0]==z['target'][0] else 'dwa kanały'
                lines.append('{} ⇒ {}   ·   {}   ·   {}   ·   {}/{} i {}/{}'.format(
                    label(a),label(z['target']),state,relation,*s[0],*s[1]))
                hits+=1
                if hits>=4:break
            if hits>=4:break
        if not hits:lines.append('Żadna z badanych przesłanek nie wystąpiła.')
        if hits>=4:lines.append('Pokazano pierwsze cztery zależności.')
        lines.append('Współwystępowanie w oknie. Bez informacji o kolejności ani przyczynie.')
    c=r.get('groups',{})
    if c.get('status')=='ready':
        lines+=['','S2  ·  Czy obecność grupy widać w pozostałych danych?',
                'Znane grupy {known}  ·  obecne {occurred}  ·  odtworzone {hits}  ·  błędne wskazania {errors}  ·  poza wzorcem {unseen}'.format(**c)]
        lines+=c['details']
        if c['occurred']+c['errors']>3:lines.append('Pokazano trzy przykłady, najpierw pomyłki.')
        lines.append('Odtworzenie po zasłonięciu grupy w pełnym oknie. Nie uzupełnia rzeczywistych luk.')
    elif c.get('status')=='partial':
        lines.append('S2  ·  niepełne okno. Nie odtwarzam brakujących danych.')
    elif c.get('status')=='limit':
        lines.append('S2  ·  ponad 24 grupy. Pominięto kosztowne porównanie.')
    if r.get('h4'):
        lines+=['','H4  ·  prognoza aktywności z wcześniejszych danych',
                '   /   '.join('{} {:.2f}'.format(k,x['p']) for k,x in zip(NAMES,r['h4'])),
                'Wynik powyżej 0,50 oznacza prognozowaną aktywność. Nie ocenia autorstwa.']
    return '\r\n'.join(lines)


def replay(db,points,base,through=None,measure=None):
    """Use one in-memory rolling history per stopped run, independent of view length."""
    import time
    rows=db.execute('''select c.i,c.utc,c.channels,c.host,c.answer,b.rev,p.mask,
           a.decision,a.proposed,a.agent,a.checked_by,a.cycle_hash,a.why,n.kind,n.digest
           from cycles c left join actions a using(i) left join notes n using(i)
           left join bindings b using(i) left join policies p on p.rev=b.rev
           where c.answer is not null and (? is null or c.i<=?) order by c.i''',(through,through))
    with_usage=db.execute("select 1 from sqlite_master where type='table' and name='usage_v1'").fetchone()
    receipts={}
    if with_usage:
        receipts={r[0]:r for r in db.execute('''select i,proposed_call,checked_call,at_ns,proof
                    from usage_v1 where (? is null or i<=?) order by i limit 4321''',(through,through))}
        if len(receipts)>4320:raise ValueError('receipt limit')
    start_row=db.execute('select start from config where id=1').fetchone()
    epoch=start_row[0] if start_row else None
    history=deque(maxlen=60)
    old=None
    seen=0
    for point,row in zip(points,rows,strict=True):
        start=time.perf_counter_ns()
        i,t,raw,h,a,rev,mask=row[:7]
        num=i+1
        if num!=point['number'] or t!=point['time']:
            raise ValueError('different snapshot')
        current=base[num]
        origin=(point.get('session'),point.get('monitor'),tuple(point.get('model_ids') or ()),rev,mask)
        if point['broken'] or origin!=old:
            history.clear()
        old=origin
        hist=list(history)
        plan,status=hypotheses(hist)
        ranking=fit_groups(hist) if status=='ready' else None
        # Issue a forecast from completed history alone. H2 eligibility only gates display.
        h4=None
        if status=='ready' and hist[-1][0]+1==num and 'prediction' in current:
            h4=forecast(hist)
        action=tuple(row[7:13]) if any(v is not None for v in row[7:13]) else None
        receipt=tuple(row[13:]) if any(v is not None for v in row[13:]) else None
        try:
            trace=check_trace(i,t,raw,h,a,rev,mask,action,receipt)
            trace['usage']=usage_state(row,receipts.get(i),epoch)
            if trace['usage'] not in ('legacy','consistent'):
                trace.update(linked=False,state='conflict' if trace['usage']=='conflict' else 'missing',
                             reason='niepotwierdzony ślad użycia',effect=None)
            counts,tokens=groups(json.loads(raw))
        except (ValueError,TypeError,KeyError,AttributeError,IndexError):
            history.clear()
            current['trace']=dict(state='missing',effect=None,reason='niespójne wejście',linked=False)
            current['semantic']=None
        else:
            previous=hist[-1][2] if hist and hist[-1][0]+1==num else frozenset()
            tests=masked(plan,tokens,tuple(v is not None for v in counts),previous)
            for z in tests:
                z['seen']=z['target'] in tokens if z['available'] else None
                if not hist or hist[-1][0]+1!=num:z['last']=None
            current['trace']=trace
            current['semantic']=dict(tests=tests,status=status,known=bool(all(origin[:2])),
                                    rules=sum(len(p[1]) for p in plan),size=len(hist),h4=h4,
                                    groups=contrast(ranking,tokens,None not in counts) if status=='ready' else {})
            if (current['learn'] and trace['linked'] and trace['effect']=='summary'
                    and None not in counts and len(tokens)<=MAX_TYPES):
                history.append((num,counts,tokens))
        seen+=1
        if measure is not None:measure.append((time.perf_counter_ns()-start)/1e6)
    if seen!=len(base):
        raise ValueError('prefix mismatch')
    return base
