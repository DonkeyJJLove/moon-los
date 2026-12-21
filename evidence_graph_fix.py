"""Lossless evidence store with bounded, explicitly paginated model context."""
import json
from observation_time_fix import observation_stamp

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
