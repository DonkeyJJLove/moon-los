"""Pure checks on approved, pseudonymised metadata. Times are integer milliseconds."""
import json
import re

NEEDS = {
    'L1':'Moc, kalibracja, czas odcinka i stan interfejsu',
    'L2':'Dwie wersje topologii i dopuszczalny plan łącza',
    'L3':'Para końców, wersja trasy i plan komunikacji',
    'L4':'Początki i czas trwania przepływów, kierunek, retransmisje',
    'L5':'Generacja sesji i decyzja właściwa dla operacji',
    'L6':'Pokwitowania przyjęcia, interpretacji i przekazania',
    'L7':'Operacja, polityka i niezależny odczyt skutku'}
FIELDS=set(('id space run layers source source_version independent_origin subject object relation '
            'observed_from observed_until available_at precision_ms clock_error_ms unit value '
            'coverage quality policy_ref transform_ref evidence_ids').split())
ALIAS=re.compile(r'[A-Za-z0-9_-]{1,48}')


def link(a,b):
    def drift(x):
        return x['precision_ms']+x['clock_error_ms']
    same=all(a[k]==b[k] for k in ('space','run'))
    confirmed=same and bool(a.get('operation')) and a['operation']==b.get('operation')
    return dict(confirmed=confirmed,
                precedes=same and a['observed_until']+drift(a)<b['observed_from']-drift(b),
                support=len({a['independent_origin'],b['independent_origin']}))


def numbers(x):
    if type(x)!=list or any(type(n)!=int or n<0 for n in x):
        raise ValueError('non-negative integers')
    return x


def assess(layer,v,policy):
    if layer=='L1':
        power=numbers(v['watts'])
        seconds=numbers([v['seconds']])[0]
        if seconds==0:raise ValueError('duration')
        x,y=numbers(v['errors'])
        return dict(joules=seconds*sum(power),errors=y-x if y>=x else None,
                    outside=None if policy is None else [j+1 for j,w in enumerate(power) if not policy[0]<=w<=policy[1]],
                    support=1+int(v.get('calibrated') is True))
    if layer in ('L2','L3'):
        routes=v.get('routes',[])
        if policy is not None and type(policy)!=bool:raise ValueError('plan')
        return dict(changed=v['before']!=v['after'],allowed=policy,
                    route_changed=len(set(routes))>1,ambiguous=bool(v.get('simultaneous')))
    if layer=='L4':
        starts=sorted(numbers(v['starts']))
        gap=max((b-a for a,b in zip(starts,starts[1:])),default=None)
        return dict(longest=gap,exceeded=None if gap is None or policy is None else gap>policy)
    if layer=='L5':
        def grant(t):
            valid=[(when,yes) for when,yes,g in policy or [] if when<=t and
                   type(yes)==bool and g is not None and g==v.get('generation')]
            newest=max((k for k,_ in valid),default=None)
            values={y for k,y in valid if k==newest}
            return values.pop() if len(values)==1 else None
        return dict(allowed=[grant(t) for t in numbers(v['times'])])
    if layer=='L6':
        if len(v)!=3:raise ValueError('receipts')
        if any(x is None for x in v):return dict(changed_at=None)
        receipts=[json.dumps(x,sort_keys=True,allow_nan=False) for x in v]
        return dict(changed_at=[j for j in (1,2) if receipts[j]!=receipts[j-1]])
    if layer=='L7':
        # Independently confirmed effects, not the number of attempted requests.
        receipts=numbers(v['receipts'])
        total=sum(receipts) if receipts else None
        return dict(total=total,exceeded=total>policy if total is not None and policy is not None else None)
    raise ValueError('layer')


def safe_value(x,depth=0):
    if depth>6:return False
    if isinstance(x,dict):return len(x)<=32 and all(ALIAS.fullmatch(k) and safe_value(v,depth+1) for k,v in x.items())
    if isinstance(x,list):return len(x)<=4096 and all(safe_value(t,depth+1) for t in x)
    return x is None or type(x) in (int,bool) or type(x)==str and ALIAS.fullmatch(x)


def evaluate_layers(snapshot,observations,policies):
    result={k:dict(coverage='missing',required=need,available=[],observations=[],origins=[],
                   check='Porównaj z niezależnym źródłem i wersją planu',alternative='Zmiana obserwatora')
            for k,need in NEEDS.items()}
    for key,source in [('L5','session'),('L6','sources'),('L7','operation')]:
        if snapshot.get(source):
            result[key].update(coverage='partial',available=[source],origins=['local'],
                               scope={'L5':'Tylko sesja obserwatora','L6':'Agregaty → projekcja',
                                      'L7':'Tylko lokalny rejestr'}[key])
    ids=set()
    for x in observations:
        if set(x)!=FIELDS or not safe_value(x) or x['id'] in ids:raise ValueError('LayerObservation/1')
        ids.add(x['id'])
        if (x['space'],x['run'])!=(snapshot['space'],snapshot['run']):raise ValueError('scope')
        numbers([x[k] for k in ('observed_from','observed_until','available_at','precision_ms','clock_error_ms')])
        if not x['observed_from']<=x['observed_until']<=x['available_at']<=snapshot['cutoff_ms']:
            raise ValueError('interval')
        if not x['layers'] or not x['independent_origin'] or not x['unit']:raise ValueError('origin')
        if not set(x['evidence_ids'])<=set(snapshot.get('evidence_ids',[])):raise ValueError('identity')
        for layer in x['layers']:
            row=result[layer]
            if x['coverage'] not in ('full','partial','missing','conflict','out_of_scope'):raise ValueError('coverage')
            row['available'].append(x['source'])
            row['origins']=sorted(set(row['origins']+[x['independent_origin']]))
            state=x['coverage'] if x['quality']=='ok' else 'conflict'
            if row['observations'] and row['coverage']!=state:state='conflict'
            row['coverage']=state
            rule=policies.get(x['policy_ref'])
            if rule and not (rule['from']<=x['observed_from'] and x['observed_until']<=rule['until']
                             and rule['subject']==x['subject']):rule=None
            verdict=assess(layer,x['value'],rule['value'] if rule else None) if state=='full' else None
            row['observations'].append(dict(id=x['id'],subject=x['subject'],object=x['object'],
                                            source_version=x['source_version'],expected=rule,result=verdict))
    return result
