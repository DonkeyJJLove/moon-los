"""Causal replay and exploratory hypotheses. No writes or automatic actions."""
from collections import Counter, deque

def fresh(cycle, report, running):
    return running is True and all(type(x) in (float,int) and 0<=x<=125 for x in (cycle,report))

def consecutive(old, sample):
    return bool(old and sample and sample[0]==old[0]+1 and 0<sample[1]-old[1]<=90)

def uint(value):
    if type(value) is int and value>=0:return value
    if isinstance(value,str) and value.isascii() and value.isdecimal() and len(value)<=12:return int(value)
    return None

def committed_rows(lines,errors=None,seen=None):
    """Stream legacy readings or a complete, flushed batch and its receipt.
    The digest covers UTF-8 data lines joined by LF, without a trailing LF.
    Only the most recent, contiguous batch can be completed. Bound retained data.
    """
    import datetime as dt
    import hashlib,json
    if seen is None:seen={}
    def unique(pairs):
        obj=dict(pairs)
        if len(pairs)!=len(obj):raise ValueError('duplicate field')
        return obj
    def error():
        if errors is not None:errors[0]+=1
    pending=[]
    for raw in lines:
        try:
            if isinstance(raw,bytes):raw=raw.decode('utf-8-sig')
            raw=raw.rstrip('\r\n')
            item=json.loads(raw,object_pairs_hook=unique)
            if type(item)!=dict:raise ValueError()
            if 'commit' in item:
                timestamp=item['available']
                at=dt.datetime.fromisoformat(timestamp.replace('Z','+00:00'))
                if (not pending or at.tzinfo is None or type(item['rows']) is not int
                    or len(pending)!=item['rows'] or pending[0][1]['batch']!=item['commit']
                    or item['sha256'].lower()!=hashlib.sha256('\n'.join(s for s,_ in pending).encode()).hexdigest()
                    or len({d['name'] for _,d in pending})!=len(pending)
                    or len({(d['session'],d['run']) for _,d in pending})!=1
                    or any(dt.datetime.fromisoformat(d['utc'].replace('Z','+00:00'))>at for _,d in pending)):
                    raise ValueError()
                for _,d in pending:
                    if d.get('state')=='OK' and 'ids' in d:
                        ids=d['ids']
                        if (not isinstance(ids,dict) or any(type(n) is not int or n<=0 for n in ids.values())
                            or sum(ids.values())!=uint(d.get('count'))):raise ValueError()
                first=pending[0][1]
                identity=(first['run'],first['session'],first['batch'])
                proof=(item['sha256'].lower(),timestamp)
                if identity in seen:
                    if seen[identity]!=proof:error()
                    pending=[]
                    continue
                seen[identity]=proof
                for _,d in pending:yield dict(d,available=timestamp,confirmed=True)
                pending=[]
            elif 'batch' in item:
                if not all(type(item[k]) is str and item[k] for k in ('batch','session','run','name')):
                    raise ValueError()
                if pending and item['batch']!=pending[0][1]['batch']:
                    error();pending=[]
                if len(pending)>=24:raise ValueError()
                pending.append((raw,item))
            else:
                if pending:error();pending=[]
                # Pre-receipt writers timestamped BEFORE the append.
                item['confirmed']=False
                yield item
        except (ValueError,TypeError,AttributeError,KeyError,OverflowError):
            error();pending=[]
    if pending:error()

def interval(events,left,right,run=None):
    """Use observer time. Legacy entries have no proven run or availability."""
    out=dict(last=None,inner=None,edge=None,n=0,quality='brak',cost_ms=None)
    if left is None or not 0<right-left<=90:return out
    items=[x for x in events if left<x['utc']<=right and x.get('available',x['utc'])<=right
           and (not run or x.get('run',run)==run)]
    if not items:return out
    last=items[-1]
    if any(not uint(x.get('pace')) or (x.get('state')=='OK' and uint(x.get('count')) is None)
           or (x.get('cursor') is not None and uint(x.get('cursor')) is None) for x in items):
        out['quality']='niespójny odcinek'
        return out
    if right-last['utc']>min(90,uint(last['pace'])+5):return out
    if last['state']=='OK':out['last']=int(last['count'])
    if any(v['state']!='OK' for v in items):
        out['quality']='luka lub kolejka'
        return out
    if len({v.get('session') for v in items})>1:
        out['quality']='zmiana sesji'
        return out
    inner=[];edge=0;prev=None;cursor=None
    for v in items:
        start=v.get('from');n=int(v['count']);pos=uint(v.get('cursor'))
        if (n<0 or start is None or start>=v['utc'] or v.get('available',v['utc'])<v['utc']
            or (prev is not None and (v['utc']<=prev or start<prev))
            or (pos is not None and cursor is not None and (pos<cursor or (pos==cursor and n>0)))):
            out['quality']='niespójny odcinek'
            return out
        prev=v['utc'];cursor=pos
        if start>=left:inner.append(n)
        else:edge+=n
    if not inner:return out
    cost=[v.get('elapsed_ms') for v in items]
    bound=all(v.get('run') and v.get('session') and 'available' in v and v.get('confirmed') is True for v in items)
    out.update(edge=edge,inner=sum(inner),n=len(inner),quality='powiązany' if bound else 'rekonstrukcja',
               cost_ms=sum(cost) if None not in cost else None)
    return out

def signature(feeds):
    return tuple((f[0],f[1],tuple(sorted(f[2].items()))) for f in feeds)

def collision_bound(pairs):
    groups={}
    for x,label in pairs:groups.setdefault(x,Counter())[label]+=1
    return (sum(sum(g.values())-max(g.values()) for g in groups.values()),sum(sum(g.values()) for g in groups.values()))

def relation_mask(counts):
    return tuple(None if n is None else int(n>0) for n in counts)

def challenger(history):
    """H3. Per-channel mixture of i.i.d. and lagged Bernoulli predictors.
    Compare marginal likelihoods on exactly the same contiguous pairs for
    each lag. No pair may cross an excluded row. Only use the known past.
    """
    import math
    def log_marginal(n,k):
        return math.lgamma(k+.5)+math.lgamma(n-k+.5)-math.lgamma(n+1)-math.log(math.pi)
    rows=[(i,relation_mask(x)) for i,x in history]
    n=len(rows)
    probs=[];dominant=[];freq=[]
    for col in range(4):
        values=[x[col] for _,x in rows]
        prior=(sum(values)+.5)/(n+1)
        freq.append(prior)
        experts=[(1.0,prior,0,n)]
        for lag in range(1,13):
            if rows[-1][0]-rows[-lag][0]!=lag-1:break
            sizes=[0,0];hits=[0,0]
            for j in range(lag,n):
                if rows[j][0]-rows[j-lag][0]!=lag:continue
                k=values[j-lag]
                sizes[k]+=1;hits[k]+=values[j]
            group=values[-lag]
            if min(sizes)<5:continue
            log_bf=sum(log_marginal(a,b) for a,b in zip(sizes,hits))-log_marginal(sum(sizes),sum(hits))
            experts.append((math.exp(log_bf)/12,(hits[group]+.5)/(sizes[group]+1),lag,sizes[group]))
        probabilities=sum(w*p for w,p,_,_ in experts)/sum(w for w,_,_,_ in experts)
        probs.append(probabilities)
        best=max(experts,key=lambda v:v[0])
        dominant.append((best[2],best[3]))
    return dict(prob=probs,base=freq,dominant=dominant,state=tuple(int(p>.5) for p in probs),
                last=rows[-1][1],mode=Counter(x for _,x in rows[-20:]).most_common(1)[0][0])

class Explorer:
    """Discover candidates on previous, mutually observed rows only.
    Ratios are summaries, not causal statements. One projection per run."""
    def __init__(self):
        self.ref=deque(maxlen=60)
        self.last=None
        self.origin=None
        self.gaps=[None]*4
    def step(self,number,stamp,counts,origin=None,blocked=False):
        if not consecutive(self.last,(number,stamp)) or origin!=self.origin:
            self.ref.clear()
            self.gaps=[None]*4
        key=(number,stamp)
        self.last=key;self.origin=origin
        x=relation_mask(counts)
        r=list(self.ref)
        out=dict(version='H2',actor='nieustalony',support=len(r),candidates=[],signals=[],
                 missing=[j for j,n in enumerate(x) if n is None],first=r[0][0] if r else None,
                 last=r[-1][0] if r else None,states=list(x),learn=False)
        for col in out['missing']:self.gaps[col]=number
        out['last_gap']=list(self.gaps)
        # Exact channel dependencies keep independent evidence observable.
        if len(r)>=20:
            for j,n in enumerate(counts):
                if n is None:continue
                medians=[sorted(v[1][j] for v in r[-k:])[k//2] for k in (5,20)]
                if n>=max(100,8*max(1,max(medians))):
                    out['signals'].append(dict(type='wolumen',inputs=[j],observed=n,baseline=medians))
            for a in range(4):
                for b in range(4):
                    if a==b:continue
                    for lag in (0,1):
                        sample=[(i,u[b]) for (i,u),(j,v) in zip(r[lag:],r) if i==j+lag and v[a]>0]
                        if len(sample)<10:continue
                        y=sum(n>0 for _,n in sample)
                        if min(y,len(sample)-y)>0:continue
                        expect=int(y>0)
                        before=(r[-1][1][a]>0 if r[-1][0]+1==number else None) if lag else x[a]
                        missing=before is None or x[b] is None
                        rule=dict(type='następstwo' if lag else 'współwystępowanie',inputs=[a,b],
                                  lag=lag,opportunities=len(sample),expected=expect,observed=x[b],
                                  active=bool(before),unavailable=missing,violations=int(not missing and before and x[b]!=expect))
                        out['candidates'].append(rule)
                        if rule['violations']:out['signals'].append(rule)
            if r[-1][0]+1==number:
                last=relation_mask(r[-1][1])
                transitions=Counter(relation_mask(u[1]) for v,u in zip(r,r[1:])
                                     if u[0]==v[0]+1 and relation_mask(v[1])==last)
                if sum(transitions.values())>=5:
                    expected,hits=transitions.most_common(1)[0]
                    out['alternative']=challenger(r)
                    out['prediction']=dict(state=expected,support=hits,total=sum(transitions.values()),
                                             match=x==expected if None not in x else None)
        out['learn']=not (blocked or out['signals'] or None in x)
        if out['learn']:self.ref.append((number,tuple(counts)))
        return out

def cycle_state(start,finish,observed,cutoff,deadline):
    if start is None:return 'brak początku'
    if finish is not None and start<=finish<=cutoff:
        return 'zamknięty' if finish<=deadline else 'spóźniony'
    return 'ucięty' if not observed else 'otwarty' if cutoff<deadline else 'bez potwierdzenia'

def evaluate(sample,variant,history):
    """Synthetic operation replay. No actor labels or future state in input."""
    n,expected,finish,complete,age,limit,priority=sample
    if variant=='A':return priority
    if variant=='B':return None if n is None else int(n>100)
    if variant=='C':
        if n is None or len(history)<20:return None
        return int(n>max(5,2*max(sorted(history[-k:])[k//2] for k in (5,20))))
    if variant=='D':return int(finish!=expected or age>limit)
    if variant=='E':
        if not complete or finish is None or expected is None:return None
        return int(finish!=expected or age>limit)
    raise ValueError('unavailable variant')


class Archive:
    """Immutable revisions for validation. A rollback is another revision."""
    def __init__(self):self.revisions=[]
    def commit(self,run,current,windows):
        ids=tuple(windows)
        if not run or not ids or not all(type(j)==int and 0<j<current for j in ids) or sorted(set(ids))!=list(ids):
            raise ValueError('scope')
        self.revisions.append((run,current,ids))
    def restore(self,run,revision):
        if not 0<revision<=len(self.revisions):raise ValueError('revision')
        key,current,windows=self.revisions[revision-1]
        if key!=run:raise ValueError('run')
        self.commit(key,current,windows)

def explore(points,blocked):
    model=Explorer()
    import datetime as dt
    for p in points:
        r=model.step(p['number'],dt.datetime.fromisoformat(p['time']).timestamp(),p['counts'],
                     (p.get('session'),p.get('monitor'),tuple(p.get('model_ids') or ())),p['number'] in blocked or p.get('decision')!='ALLOW' or p.get('proposed')!='summary')
        yield p['number'],r

def forecast_audit(sequence):
    """Cumulative scoring at t. Never feed scored labels into training."""
    audit=dict(n=0,hits=0,quiet=0,active=0,active_hits=0,missing=0,skipped=0)
    import math
    paired=dict(n=0,active=0,brier=0.,base_brier=0.,loss=0.,base_loss=0.)
    for name in ('h3','mode','last'):
        paired.update({name:0,name+'_active':0,name+'_false':0})
    for i,r in sequence:
        if 'prediction' not in r:audit['skipped']+=1
        elif r['prediction']['match'] is None:audit['missing']+=1
        else:
            hit=int(r['prediction']['match'])
            activity=int(any(r['states']))
            audit['n']+=1
            audit['hits']+=hit
            audit['quiet']+=1-activity
            audit['active']+=activity
            audit['active_hits']+=activity*hit
            if 'alternative' in r:
                alt=r['alternative']
                paired['n']+=1
                paired['active']+=activity
                for name,key in [('h3','state'),('mode','mode'),('last','last')]:
                    matched=int(tuple(alt[key])==tuple(r['states']))
                    paired[name]+=matched
                    paired[name+'_active']+=matched*activity
                    paired[name+'_false']+=int(not activity and any(alt[key]))
                for name,pkey in [('','prob'),('base_','base')]:
                    for y,p in zip(r['states'],alt[pkey]):
                        paired[name+'brier']+=(p-y)**2
                        paired[name+'loss']-=math.log(p if y else 1-p)
        yield i,dict(r,comparison=audit.copy(),paired=paired.copy())

def describe(r):
    names=('System','Application','Defender','Security')
    lines=['H2  ·  kandydat w odtworzeniu  ·  wykonawca nieustalony',
           'Dopuszczone wcześniejsze okna '+str(r['support'])+' / 60   ·   minimum 20']
    if 'comparison' in r:
        c=r['comparison']
        if c['n']:
            lines.append('Do tego okna na tych samych prognozach   ·   trafienia H2 {hits}/{n}   ·   zawsze zero {quiet}/{n}'.format(**c))
            if c['hits']<=c['quiet']:lines.append('Brak przewagi liczby trafień nad prognozą samych zer.')
            if c['active']:lines.append('Zgodność całego wektora przy aktywności {active_hits}/{active}'.format(**c))
        else:lines.append('Brak ocenialnej prognozy w tej części historii.')
        lines.append('Bez prognozy {skipped}   ·   niepełny wynik {missing}'.format(**c))
    z=r.get('paired',{})
    if z.get('n'):
        lines.append('Próba H3  ·  trafienia {h3}/{n}   ·   poprzedni stan {last}/{n}   ·   moda 20 okien {mode}/{n}'.format(**z))
        if z['active']:
            lines.append('Przy aktywności   ·   H3 {h3_active}/{active}   ·   poprzedni {last_active}/{active}   ·   moda {mode_active}/{active}'.format(**z))
        lines.append('Prognozy aktywności w ciszy H3 {}/{}   ·   Brier na kanał {:.4f}   ·   częstość {:.4f} (niżej lepiej)'.format(
            z['h3_false'],z['n']-z['active'] if z['n']>z['active'] else '—',z['brier']/(4*z['n']),z['base_brier']/(4*z['n'])))
    if 'alternative' in r:
        alt=r['alternative']
        lines.append('H3  ·  prawdopodobieństwo dodatniego licznika w kanale, wyłącznie badawczo')
        for label,p,(lag,n) in zip(names,alt['prob'],alt['dominant']):
            lines.append('{}   {:.1%}   ·   {}   ·   n={}'.format(label,p,'częstość' if not lag else 'opóźnienie '+str(lag),n))
    for label,gap in zip(names,r.get('last_gap',[])):
        if gap is not None:lines.append(label+'   ·   ostatnia luka w odcinku #'+str(gap))
    if r['support']<20:lines.append('Brak podstawy porównania')
    else:
        lines.append('Zakres od #{} do #{}   ·   odchylenia {}'.format(r['first'],r['last'],len(r['signals'])))
        for v in r['signals']:
            if v['type']=='wolumen':lines.append(names[v['inputs'][0]]+' · licznik '+str(v['observed'])+' · mediany 5/20 '+str(v['baseline']))
        for q in r['candidates']:
            a,b=q['inputs']
            reason='brak dowodu' if q['unavailable'] else 'odchylenie' if q['violations'] else 'warunek nieaktywny' if not q.get('active') else 'zgodne'
            lines.append('{} → {}   ·   przesunięcie {}   ·   oczekiwane {}   ·   n={}   ·   {}'.format(
                names[a],names[b],q['lag'],'zdarzenia' if q['expected'] else 'zero',q['opportunities'],reason))
        if 'prediction' in r:
            p=r['prediction']
            lines.append('Przewidywana aktywność K1–K4 '+str(p['state'])+'   ·   wsparcie {}/{}'.format(p['support'],p['total']))
    lines.append('Okno poza nauką.' if not r['learn'] else 'Okno dopuszczone do następnego kroku odtworzenia.')
    lines.append('Te same liczniki nie potwierdzają związku przyczynowego. Zbadaj zmianę dostępu i obciążenia.')
    return '\r\n'.join(lines)

def corrected(sample,elapsed):
    """Separate measured elapsed time from time of receipt. No imputation."""
    _,target,done,full,received,limit,_=sample
    if not full or target is None or done is None:return None
    if type(elapsed) not in (int,float) or not 0<=elapsed<=received:return None
    return int(done!=target or elapsed>limit)

def corroborate(sample,elapsed,receipt):
    """Lab only. A second, matched observation must be available by cutoff.
    Its outcome describes the same operation. It is not a second vote.
    """
    primary=corrected(sample,elapsed)
    if receipt is None:return primary
    _,target,done,full,observed,limit,_=sample
    value,ms=receipt
    if (type(value) is not int or type(target) is not int or
            type(ms) not in (int,float) or not 0<=ms<=observed):
        return None
    if full and done is not None and value!=done:return None
    alternate=int(value!=target or ms>limit)
    if primary is not None and (primary!=alternate or abs(elapsed-ms)>2):return None
    return alternate
