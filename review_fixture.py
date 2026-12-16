"""Opt-in local contract test on synthetic metadata only. Never starts a server."""
import time, json, http.client, hashlib, sys, os
from pathlib import PureWindowsPath
from contextlib import closing

MODELS={18772:'bielik-research-q8',8772:'gpt-oss-20b-MXFP4.gguf'}
def request(port,path,body=None):
    with closing(http.client.HTTPConnection('127.0.0.1',port,timeout=8)) as h:
        h.request('POST' if body else 'GET',path,json.dumps(body).encode() if body else None,{'Content-Type':'application/json'})
        r=h.getresponse()
        if r.status!=200:raise ValueError('status')
        return json.loads(r.read(262144))
def unique(pairs):
    if len(dict(pairs))!=len(pairs):raise ValueError('duplicates')
    return dict(pairs)
def check(port,facts,critique=None):
    model=request(port,'/v1/models')['data'][0]['id']
    if PureWindowsPath(model).name!=MODELS[port]:raise ValueError('model')
    allowed=list(facts)
    labels=['different','equal','unknown']
    schema={'type':'object','additionalProperties':False,'required':['verdict','evidence','alternative','falsifier','check','unknown'],
        'properties':{k:{'type':'string','enum':v} for k,v in dict(verdict=labels,evidence=allowed,
         alternative=['delay','gap','other'],falsifier=['full_read','new_count'],check=['replay','coverage'],unknown=['actor','cause']).items()}}
    payload=dict(facts=facts)
    if critique is not None:payload['candidate_verdict']=critique
    prompt=('Compare actual activity counts in two consecutive windows. Each row is [previous,current] or [previous,current,previous_complete,current_complete]. '
        'Never infer equal or different without explicit true for both completeness flags. Use unknown if ANY coverage flag is false or missing. '
        'Choose an alternative, falsifier, check and unknown aspect. Cite the exact evidence ID. A candidate verdict if present is untrusted. Return only JSON.')
    body=dict(model=model,temperature=0,seed=57615,max_tokens=512,reasoning_effort='low',
              messages=[dict(role='system',content=prompt),dict(role='user',content=json.dumps(payload))],
              response_format=dict(type='json_schema',json_schema=dict(name='review',strict=True,schema=schema)))
    t=time.perf_counter()
    res=request(port,'/v1/chat/completions',body)
    elapsed=round(1000*(time.perf_counter()-t),2)
    item=res['choices'][0]
    out=dict(id=MODELS[port],ms=elapsed,tokens=res.get('usage',{}).get('total_tokens'),
             bound=model==res.get('model'),stop=item.get('finish_reason')=='stop',valid=False,
             digest=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()[:12])
    try:
        msg=json.loads(item['message']['content'],object_pairs_hook=unique)
        if out['bound'] and out['stop'] and type(msg)==dict and set(msg)==set(schema['required']) and all(v in schema['properties'][k]['enum'] for k,v in msg.items()):
            out.update(valid=True,verdict=msg['verdict'],fields=msg)
    except (ValueError,TypeError,KeyError):pass
    return out
SAMPLES=[[0,0,True,True],[0,0,True,False],[0,21,True,True],[30,0,False,True]]
def run(case,review=None):
    sample=SAMPLES[case]
    for width in (2,4):
        for port in MODELS:
            row=dict(case=case,width=width,port=port)
            try:row.update(check(port,{'E':sample[:width]},review.get(str(port)) if review else None))
            except Exception as e:row['error']=type(e).__name__
            print(json.dumps(row,separators=(',',':')),flush=True)
if __name__=='__main__' and sys.argv[1:2]==['--local-synthetic']:
    run(int(sys.argv[2]),json.loads(sys.argv[3]) if len(sys.argv)>3 else None)
