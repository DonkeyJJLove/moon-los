"""One pre-specified renewal control. Never feed an answer back into the monitor.
Use only eligible consecutive history and compare on exactly H4's scored set.
A tie or fewer than four reference transitions gives the silent forecast.
"""
from collections import Counter,deque
import json
import alarm12
import semantics
from study_release16 import next_guess
from audit_validation import digest

ZERO=(0,0,0,0)


def renewal(hist,cut):
    if (len(hist)>60 or not hist or hist[-1][0]!=cut or
            any(b[0]<=a[0] for a,b in zip(hist,hist[1:]))):raise ValueError('prefix')
    # For each possible prediction point the state is the time since the last
    # nonempty window and the pattern in that window. Never link over a break.
    transitions={}
    state=None
    last=None
    for i,counts,_ in hist:
        if i!=last and last is not None:state=None
        y=tuple(int(c>0) for c in counts)
        if state is not None:transitions.setdefault(state,Counter())[y]+=1
        if any(y):state=(y,0)
        elif state is not None:state=(state[0],state[1]+1)
        last=i+1
    support=transitions.get(state,Counter())
    if sum(support.values())<4:return ZERO
    nearest=support.most_common(2)
    if len(nearest)>1 and nearest[0][1]==nearest[1][1]:return ZERO
    return nearest[0][0]


def run(db):
    view=alarm12.shadow_replay(db)
    hist=deque(maxlen=60)
    scores={name:Counter() for name in ('h4','last','renewal','zero')}
    pred=None
    locks=[]
    for i,raw in db.execute('select i,channels from cycles where answer is not null order by i'):
        n=i+1
        counts,tokens=semantics.groups(json.loads(raw))
        good=None not in counts
        if pred is not None and pred['for']==n and pred['h4'] is not None and good:
            y=tuple(int(k>0) for k in counts)
            for name,out in scores.items():
                p=pred[name]
                out.update(n=1,exact=int(p==y),active=int(any(y)),active_exact=int(any(y) and p==y),
                           false=int(any(p) and not any(y)),missed=int(any(y) and not any(p)))
        r=view[n]
        s=r['semantic']
        if not s or not s['size']:hist.clear()
        if s and len(hist)!=s['size']:raise ValueError('eligibility')
        if (s and r['learn'] and r['trace']['linked'] and r['trace']['effect']=='summary'
                and good and len(tokens)<=semantics.MAX_TYPES):
            hist.append((n,counts,tokens))
        pred=next_guess(n,good,list(hist))
        if pred['h4'] is not None:
            pred.update(renewal=renewal(list(hist),n),zero=ZERO)
        locks.append(digest(pred))
    return dict(method='R-prequential',locked=digest(locks),scores=scores)
