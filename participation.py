"""A1 edges and A2 role evidence. Offline after producer verification, never an identity provider or executor.
An edge has a scoped call ID AND payload digest. A separate observer must name
the exact version of the write it read back. No prompt, user or payload stored.
"""
import argparse
from collections import Counter
import json
import re
from audit_validation import digest
from qualify_actor import FIELDS, key, read, require, validate

COMMON = {'run','operation','object','generation','source','stage','at','available','verified'}
SCHEMAS = {'produce':{'call','value'}, 'consume':{'uses','effect'}, 'observe':{'record','effect'}}
HEX = re.compile('[a-f0-9]{64}')


def token(v):
    return type(v) is str and 0<len(v)<=128 and v.strip()==v


def shape(event):
    require(type(event) is dict and type(event.get('stage')) is str and event['stage'] in SCHEMAS)
    stage=event['stage']
    require(set(event)==COMMON|SCHEMAS[stage])
    require(type(event['verified']) is bool)
    for name in ('at','available','generation'):
        require(type(event[name]) is int and event[name]>=0)
    for name in ('run','operation','source','object'):
        require(token(event[name]))
    for name in ('effect','value','record'):
        if name in event:require(token(event[name]) and HEX.fullmatch(event[name]))
    if stage=='produce':
        require(token(event['call']))
    if stage=='consume':
        require(type(event['uses']) is list and 1<=len(event['uses'])<=16)
        for link in event['uses']:
            require(type(link) is list and len(link)==2 and token(link[0])
                    and token(link[1]) and HEX.fullmatch(link[1]))


def write_id(record):
    # Receipt arrival and local verification are not part of the producer's statement.
    return digest({k:v for k,v in record.items() if k not in ('verified','available')})


def classify(c,events,registry):
    """What is backed by the input at the deadline? Unused outputs do not vote."""
    def no(reason):
        return dict(answer=None,ai_used=None,roles=[],reason=reason,delay=None,links=[])
    rows=[]
    delivered=set()
    for e in events:
        if e['available']>c['deadline']:continue
        if key(e)!=key(c):return no('wrong operation')
        # Delivery of the very same write or readback may be retried.
        # Production call IDs, by contrast, must be unique.
        if e['stage']!='produce':
            marker=digest(e)
            if marker in delivered:continue
            delivered.add(marker)
        rows.append(e)
    causes=Counter(r['stage'] for r in rows)
    if not rows:return no('no timely evidence')
    if any(not e['verified'] or e['source'] not in registry for e in rows):return no('untrusted')
    if any(e['object']!=c['object'] or e['generation']!=c['generation'] for e in rows):
        return no('wrong object or generation')
    if any(not c['at']<=e['at']<=e['available'] for e in rows):return no('clock')
    if causes['consume']!=1 or causes['observe']!=1:
        return no('ambiguous' if causes['consume']>1 or causes['observe']>1 else 'incomplete')
    use=next(e for e in rows if e['stage']=='consume')
    obs=next(e for e in rows if e['stage']=='observe')
    if registry[use['source']]!='writer' or registry[obs['source']]!='reader':
        return no('wrong role')
    if 'policy' in c:
        for e in (use,obs):
            if (e['policy']!=c['policy'] or e['next_generation']!=c['generation']+1
                    or not e['complete'] or not e['committed']):
                return no('unconfirmed transition')
    if (('policy' not in c and use['effect']!=c['effect']) or obs['effect']!=use['effect']
            or obs['record']!=write_id(use) or obs['at']<=use['at']):
        return no('wrong effect or receipt')
    results={}
    for e in rows:
        if e['stage']!='produce':continue
        if registry[e['source']] not in ('agent','script','person'):return no('wrong role')
        if e['call'] in results:return no('call collision')
        results[e['call']]=e
    ids=[a for a,_ in use['uses']]
    if len(set(ids))!=len(ids):return no('duplicate link')
    roles=set()
    needed=[use,obs]
    for call,value in use['uses']:
        if call not in results:return no('missing producer')
        item=results[call]
        if item['value']!=value or item['at']>=use['at']:return no('wrong input')
        roles.add(registry[item['source']])
        needed.append(item)
    if len(roles)==1:
        answer=next(iter(roles))
    elif {'person','agent'}<=roles:
        answer='mixed'
    else:
        answer=None
    return dict(answer=answer,roles=sorted(roles),ai_used='agent' in roles,
                reason='consumption and readback' if answer else 'outside taxonomy',
                delay=max(e['available'] for e in needed)-c['at'],
                links=[digest(e) for e in needed])


def lock_transitions(cohort,events,registry,expected):
    """External custodian verifies the parties before passing pseudonymous statements."""
    return lock(cohort,events,registry,expected,transitions=True)


def lock(cohort,events,registry,expected,*,transitions=False):
    """The custodian must lock both the cohort and trusted registration ahead of scoring."""
    require(bool(cohort) and type(cohort) is list and type(events) is list and type(registry) is dict)
    require(all(token(s) and t in ('person','script','agent','writer','reader') for s,t in registry.items()))
    require({'writer','reader'}<=set(registry.values()))
    require(digest([cohort,registry])==expected)
    idx={}
    for row in cohort:
        require(type(row) is dict and type(row.get('generation')) is int and row['generation']>=0)
        fields=FIELDS|{'policy'} if transitions else FIELDS
        validate({k:v for k,v in row.items() if k!='generation'},fields)
        effect_ok=(row['effect']=='compare-readback') if transitions else HEX.fullmatch(row['effect'])
        require(key(row) not in idx and row['at']<=row['deadline']<=row['at']+300 and effect_ok)
        idx[key(row)]=[]
    for e in events:
        if transitions and type(e) is dict and e.get('stage') in ('consume','observe'):
            extra={'policy','next_generation','complete','committed'}
            require(extra<=e.keys() and token(e['policy']) and type(e['next_generation']) is int
                    and type(e['complete']) is bool and type(e['committed']) is bool)
            shape({k:v for k,v in e.items() if k not in extra})
        else:shape(e)
        require(key(e) in idx)
        idx[key(e)].append(e)
    decisions=[]
    for row in cohort:
        records=idx[key(row)]
        result=classify(row,records,registry)
        decisions.append(dict(run=row['run'],operation=row['operation'],group=row['group'],**result))
    visible=[e for row in cohort for e in idx[key(row)] if e['available']<=row['deadline']]
    output=dict(schema=2,cohort=expected,source='A2',sources=sorted(registry),mode='transition-A2' if transitions else 'consumption-A2',
                observations=digest(sorted(digest(e) for e in visible)),decisions=decisions)
    return dict(output,sha256=digest(output))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('cohort','events','registry','expected'):p.add_argument(name)
    p.add_argument('--transitions',action='store_true')
    a=p.parse_args()
    freeze=lock_transitions if a.transitions else lock
    print(json.dumps(freeze(read(a.cohort),read(a.events),read(a.registry),a.expected),sort_keys=True))
