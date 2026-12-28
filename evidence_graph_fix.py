"""Lossless evidence store with bounded, explicitly paginated model context."""
import json
from observation_time_fix import observation_stamp

# Only fields that can falsify a supported process/object hypothesis enter L0.
# Values are bounded metadata; event messages remain outside the model packet.
IDENTITY_FIELDS = (
    'ProcessGuid','JobId','transferId','ClientProcessStartKey',
    'ProcessId','NewProcessId','Image','NewProcessName','Application',
    'ProcessName','ObjectName','TargetFilename','CallerProcessName',
    'CallerProcessId','TargetSid','TargetUserName','ServiceName',
)

def identity_metadata(row):
    data = row.get('data', {})
    if type(data) is not dict:
        return {}
    result = {}
    for field in IDENTITY_FIELDS:
        value = field_value(data, field)
        if type(value) in (str, int) and type(value) is not bool:
            text = str(value).strip()
            if text and len(text) <= 160:
                result[field] = text
    return result

def build(rows):
    nodes, gaps = {}, []
    for row in rows:
        if 'gap' in row:
            gaps.append(dict(row))
            continue
        key = (row['log'], row['record'])
        if key in nodes and nodes[key] != row:
            raise ValueError('conflicting record identity')
        nodes[key] = dict(row)
    ordered = sorted(nodes.values(), key=lambda r: (observation_stamp(r), r['log'], r['record']))
    index = {}
    for i, row in enumerate(ordered):
        for field in ('ProcessGuid','JobId','transferId','ClientProcessStartKey'):
            value = row.get('data',{}).get(field)
            if value:
                index.setdefault((field,str(value).lower()),[]).append(i)
    return dict(records=ordered,gaps=gaps,relations=[dict(field=k[0],value=k[1],records=v) for k,v in sorted(index.items()) if len(v)>1])

def pages(graph, budget=6000):
    """Character budget, not tokenizer estimate; never silently truncate."""
    page=[]
    for i,row in enumerate(graph['records']):
        item=dict(E=i+1,record=row)
        if len(json.dumps([item],ensure_ascii=False))>budget:
            raise ValueError('oversized evidence record')
        if page and len(json.dumps(page+[item],ensure_ascii=False))>budget:
            yield page
            page=[]
        page.append(item)
    if page:
        yield page


def reference_connections(rows):
    """Independent exhaustive oracle for the supported relation types."""
    import ntpath
    records=list(rows)
    def pid(value):
        try:return int(str(value),0)
        except (ValueError,TypeError):return None
    def data(row):return {str(k).lower():v for k,v in row.get('data',{}).items()}
    pairs=set()
    for i,a in enumerate(records):
        ad=data(a)
        for j,b in enumerate(records):
            if i==j or not observation_stamp(a)<observation_stamp(b):continue
            bd=data(b)
            if (a.get('log')=='Microsoft-Windows-Bits-Client/Operational' and
                b.get('log')==a.get('log') and a.get('provider')==b.get('provider')=='Microsoft-Windows-Bits-Client'):
                for field,start,end in (('jobid',3,4),('transferid',59,60)):
                    value=ad.get(field)
                    if a.get('id')==start and b.get('id')==end and value and str(value).strip() not in ('','-','0') and value==bd.get(field):
                        pairs.add((i+1,j+1))
            if (a.get('log')=='Security' and b.get('log')=='Security' and
                a.get('provider')==b.get('provider')=='Microsoft-Windows-Security-Auditing' and
                a.get('id')==4688 and b.get('id') in (5156,5157,4663)):
                process=pid(ad.get('newprocessid'))
                image=ad.get('newprocessname','')
                other=bd.get('application') or bd.get('processname','')
                if not process or pid(bd.get('processid'))!=process or not image or ntpath.normcase(image)!=ntpath.normcase(other):continue
                between=[]
                for x in records:
                    if observation_stamp(a)<observation_stamp(x)<observation_stamp(b):
                        xd=data(x)
                        if x.get('log')=='Security' and x.get('provider')=='Microsoft-Windows-Security-Auditing' and (
                            (x.get('id')==4689 and pid(xd.get('processid'))==process) or
                            (x.get('id')==4688 and pid(xd.get('newprocessid'))==process)):
                            between.append(x)
                if not between:pairs.add((i+1,j+1))
    return sorted(pairs)



BITS_LOG = 'Microsoft-Windows-Bits-Client/Operational'
BITS_PROVIDER = 'Microsoft-Windows-Bits-Client'


def field_value(data, name):
    """Case-insensitive Windows metadata; ambiguous aliases are not evidence."""
    if type(data) is not dict:
        return None
    values = [v for k, v in data.items() if type(k) is str and k.casefold() == name.casefold()]
    return values[0] if len(values) == 1 and type(values[0]) in (str, int) else None


def bits_object_pairs(records):
    """Unique 3/v3 -> 16403/v0 co-reference; not a transfer-completion edge."""
    import re
    from uuid import UUID
    groups = {}
    for i, row in enumerate(records, 1):
        if row.get('log') != BITS_LOG or row.get('provider') != BITS_PROVIDER:
            continue
        if type(row.get('version')) is not int or (row.get('id'), row.get('version')) not in ((3, 3), (16403, 0)):
            continue
        data = row.get('data', {})
        try:
            job = str(field_value(data, 'JobId'))
            if not re.fullmatch(r'(?:[0-9a-fA-F-]{36}|\{[0-9a-fA-F-]{36}\})', job):
                continue
            parsed = UUID(job)
            if job.lower() not in (str(parsed), '{'+str(parsed)+'}'):
                continue
            job = parsed
            pid, start = (str(field_value(data, f)) for f in ('ProcessId', 'ClientProcessStartKey'))
            if not all(re.fullmatch(r'[1-9][0-9]{0,19}', v) for v in (pid, start)):
                continue
            if not job.int or not int(pid) < 2**32 or not int(start) < 2**64:
                continue
            rid = row['record']
            if type(rid) is not int or rid <= 0:
                continue
            stamp = observation_stamp(row)
        except (ValueError, TypeError, KeyError):
            continue
        groups.setdefault((job, int(pid), int(start)), []).append((i, row['id'], rid, stamp))
    result = []
    for group in groups.values():
        if len(group) != 2:
            continue
        a, b = sorted(group, key=lambda x: x[1])
        if a[1] == 3 and b[1] == 16403 and a[2] < b[2] and a[3] < b[3]:
            result.append((a[0], b[0]))
    return sorted(result)


def reference_bits_object_pairs(records):
    """Exhaustive reference: independent field parsing and pair enumeration."""
    import uuid
    def signature(r):
        if (r.get('log'), r.get('provider')) != (BITS_LOG, BITS_PROVIDER):
            return None
        if type(r.get('version')) is not int or (r.get('id'), r.get('version')) not in ((3, 3), (16403, 0)):
            return None
        try:
            d = r['data']
            if type(d) is not dict:
                return None
            fields = []
            for name in ('jobid', 'processid', 'clientprocessstartkey'):
                matches = [v for k,v in d.items() if isinstance(k,str) and k.lower()==name]
                if len(matches)!=1 or type(matches[0]) not in (str,int):
                    return None
                fields.append(str(matches[0]))
            j,p,k = fields
            u = uuid.UUID(j)
            if not u.int or j.lower() not in (str(u), '{'+str(u)+'}'):
                return None
            if p!=str(int(p)) or k!=str(int(k)) or not 0<int(p)<2**32 or not 0<int(k)<2**64:
                return None
            if type(r['record']) is not int or r['record']<=0:
                return None
            observation_stamp(r)
            return (u.hex,int(p),int(k))
        except (ValueError, TypeError, KeyError, AttributeError):
            return None
    sig = [signature(r) for r in records]
    return [(i+1,j+1) for i,a in enumerate(records) for j,b in enumerate(records)
            if sig[i] is not None and sig[i]==sig[j] and sig.count(sig[i])==2
            and a['id']==3 and b['id']==16403 and a['record']<b['record']
            and observation_stamp(a)<observation_stamp(b)]


def layered_graph(records, links, reference, gaps=()):
    # I2.02: equal timestamps form unordered groups; no causal promotion.
    records=list(records)
    groups={}
    facts=[]
    for i,row in enumerate(records,1):
        groups.setdefault(observation_stamp(row),[]).append(i)
        facts.append(dict(E=i,log=row['log'],record=row['record'],id=row['id'],utc=row['utc'],
                          provider=row.get('provider'),identity=identity_metadata(row)))
    def checked(pairs):
        result=set()
        for a,b in pairs:
            if not (type(a) is int and type(b) is int and 1<=a<=len(records) and 1<=b<=len(records)):
                raise ValueError('invalid endpoint')
            if observation_stamp(records[a-1])>=observation_stamp(records[b-1]):
                raise ValueError('invalid structural chronology')
            result.add((a,b))
        return result
    actual,oracle=checked(links),checked(reference)
    consistent=actual==oracle
    return dict(L0=facts,L1=[groups[t] for t in sorted(groups)],
                L2=sorted(actual) if consistent and not gaps else [],
                L3=[],oracle_ok=consistent,complete=not gaps,
                hypothesis_status='not_evaluated')


def validate_l3(graph, model, reply):
    """Advisory-only proposal; no mutation or promotion to L2."""
    kinds = {"shared_process", "shared_object", "independent_events", "unknown"}
    checks = {"process_identity", "object_identity", "coverage", "none"}
    if model not in ("bielik", "gpt-oss") or type(reply) is not dict:
        raise ValueError("invalid planner response")
    if set(reply) != {"hypothesis", "evidence", "counterhypothesis", "check"}:
        raise ValueError("invalid planner fields")
    h,c,q,refs = (reply[k] for k in ("hypothesis","counterhypothesis","check","evidence"))
    if any(type(x) is not str for x in (h,c,q)) or h not in kinds or c not in kinds or h == c or q not in checks:
        raise ValueError("invalid planner enums")
    allowed = {r["E"] for r in graph["L0"]}
    if type(refs) is not list or not 1 <= len(refs) <= 8 or any(type(x) is not int or x not in allowed for x in refs) or len(set(refs)) != len(refs):
        raise ValueError("invalid evidence references")
    return dict(model=model,hypothesis=h,evidence=tuple(refs),counterhypothesis=c,check=q,authority="advisory_only",status="unverified")
