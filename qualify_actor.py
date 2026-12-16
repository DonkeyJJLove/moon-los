"""Offline T09 adjudication. Exclude from the Windows distribution.

Only pseudonymous, previously witnessed operations. The independent custodian
keeps the cohort and prediction digests out of band. Never derive truth from
a model vote, a system channel, an application permission or the receipt itself.
"""
import argparse
import json
import math
from pathlib import Path
from audit_validation import ACTORS, digest, verify
from validate_replay import rates, score_idx

FIELDS={'run','operation','group','object','effect','at','deadline'}
WITNESS={'run','operation','object','effect','producer','available','actor','verified'}
TRUTH={'run','operation','actor','judge'}
AI={'agent','mixed'}


def key(row):
    return row['run'],row['operation']


def require(condition):
    if not condition:raise ValueError('invalid, duplicate or out-of-scope evidence')


def validate(row,fields):
    require(type(row) is dict and set(row)==fields)
    for k in fields:
        if k in ('verified',):require(type(row[k]) is bool)
        elif k in ('at','deadline','available'):require(type(row[k]) is int and row[k]>=0)
        else:require(type(row[k]) is str and 0<len(row[k])<=128 and row[k].strip()==row[k])
    if 'actor' in fields:require(row['actor'] in ACTORS)


def lock(cohort,witnesses,cohort_digest,source):
    """Make an operational attribution only when a unique witness is available."""
    require(bool(cohort) and digest(cohort)==cohort_digest and bool(source))
    index={}
    for row in cohort:
        validate(row,FIELDS)
        require(key(row) not in index and row['at']<=row['deadline']<=row['at']+300)
        index[key(row)]=[]
    for w in witnesses:
        validate(w,WITNESS)
        require(key(w) in index and w['producer']==source)
        index[key(w)].append(w)
    decisions=[]
    for row in cohort:
        available=[w for w in index[key(row)] if w['available']<=row['deadline']]
        result=None
        reason='missing'
        delay=None
        if not available:
            if index[key(row)]:reason='late'
        elif len(available)>1:reason='ambiguous'
        else:
            w=available[0]
            if not w['verified']:reason='unverified'
            elif w['available']<row['at']:reason='clock'
            elif any(w[k]!=row[k] for k in ('object','effect')):reason='different effect'
            else:
                result=w['actor']
                delay=w['available']-row['at']
                reason='witness'
        decisions.append(dict(run=row['run'],operation=row['operation'],group=row['group'],
                              answer=result,reason=reason,delay=delay))
    frozen=dict(schema=1,cohort=cohort_digest,source=source,mode='receipt-only',decisions=decisions)
    return dict(frozen,sha256=digest(frozen))


def upper(k,n,alpha):
    """Exact one-sided binomial upper limit. Use only for independent units."""
    if not n:return None
    if k==n:return 1.
    if not k:return -math.expm1(math.log(alpha)/n)
    low=k/n
    high=1.
    # For p>=k/n the mass function is nondecreasing through k.
    log_c=math.lgamma(n+1)-math.lgamma(k+1)-math.lgamma(n-k+1)
    for _ in range(52):
        p=(low+high)/2
        if p>=1:break
        ratio=(1-p)/p
        total=term=1.
        for j in range(k,0,-1):
            term*=ratio*j/(n-j+1)
            total+=term
            if term*n<1e-14:break
        cdf=log_c+k*math.log(p)+(n-k)*math.log1p(-p)+math.log(total)
        if cdf>math.log(alpha):low=p
        else:high=p
    return high


def score(bundle,locked_digest,truth,judge,independent=False,family=2):
    verify(bundle,locked_digest)
    require(type(bundle['schema']) is int and bundle['schema'] in (1,2) and judge!=bundle['source'] and type(family) is int and family>=2)
    require(type(judge) is str and judge.strip() and judge not in bundle.get('sources',[]))
    decisions=bundle['decisions']
    keys={key(r) for r in decisions}
    require(len(keys)==len(decisions) and bool(keys))
    labels={}
    outside=0
    for row in truth:
        if bundle['schema']==2 and 'roles' in row:
            require(set(row)=={'run','operation','roles','judge'})
            roles=row['roles']
            require(type(roles) is list and roles and all(x in ('agent','script','person') for x in roles)
                    and len(set(roles))==len(roles))
            real=roles[0] if len(roles)==1 else 'mixed' if 'person' in roles and 'agent' in roles else None
            if real is None:outside+=1
            label=(real,'agent' in roles)
            validate({k:v for k,v in row.items() if k!='roles'},TRUTH-{'actor'})
        else:
            validate(row,TRUTH)
            label=(row['actor'],row['actor'] in AI)
        require(row['judge']==judge and key(row) in keys and key(row) not in labels)
        labels[key(row)]=label
    matrix=[[0]*5 for _ in ACTORS]
    binary=[0]*6
    reasons={}
    times=[]
    for row in decisions:
        reason=row['reason']
        reasons[reason]=reasons.get(reason,0)+1
        if row['delay'] is not None:times.append(row['delay'])
        if key(row) not in labels:continue
        real,truth_ai=labels[key(row)]
        pred=row['answer']
        if real is not None:
            matrix[ACTORS.index(real)][4 if pred is None else ACTORS.index(pred)]+=1
        if bundle['schema']==2:
            roles=row['roles']
            require(type(roles) is list and roles==sorted(set(roles))
                    and set(roles)<={'agent','person','script'})
            used=row['ai_used']
            require(used is (('agent' in roles) if roles else None))
            category=(roles[0] if len(roles)==1 else
                      'mixed' if {'agent','person'}<=set(roles) else None)
            require(pred==category)
        else:
            used=None if pred is None else pred in AI
        binary[score_idx(used,truth_ai)]+=1
    tp,tn,fp,fn,ap,an=binary
    groups=len({r['group'] for r in decisions})
    bounds=None
    if independent and groups==len(decisions) and len(labels)==len(keys):
        fa=upper(fp+an,tn+fp+an,.05/family)
        miss=upper(fn+ap,tp+fn+ap,.05/family)
        if fa is not None and miss is not None:
            bounds=dict(fpr_upper=fa,fnr_upper=miss,recall_lower=1-miss,ber_upper=(fa+miss)/2)
    return dict(operations=len(keys),groups=groups,unlabelled=len(keys)-len(labels),
                actor_rows=ACTORS,actor_columns=ACTORS+('unknown',),actor_matrix=matrix,
                actor_abstentions=sum(line[-1] for line in matrix),labelled=len(labels),outside_taxonomy=outside,
                reasons=reasons,ai=rates(binary),counterfactual_uninstrumented_unknown=len(keys),
                receipt_delays_seconds=dict(n=len(times),max=max(times,default=None)),
                family=family,limits_95=bounds,
                attribution_only=True,release_authorization=False)


def unique(pairs):
    require(len(pairs)==len(dict(pairs)))
    return dict(pairs)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'),object_pairs_hook=unique)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='stage',required=True)
    for name,args in [('lock',('cohort','receipts','cohort_digest','source')),
                      ('score',('predictions','locked_digest','labels','judge'))]:
        cmd=sub.add_parser(name)
        for arg in args:cmd.add_argument(arg)
    cmd.add_argument('--independent',action='store_true')
    cmd.add_argument('--family',type=int,default=2)
    args=parser.parse_args()
    if args.stage=='lock':
        result=lock(read(args.cohort),read(args.receipts),args.cohort_digest,args.source)
    else:
        bundle=read(args.predictions)
        verify(bundle,args.locked_digest)
        result=score(bundle,args.locked_digest,read(args.labels),args.judge,args.independent,args.family)
    print(json.dumps(result,sort_keys=True,allow_nan=False))

if __name__=='__main__':main()
