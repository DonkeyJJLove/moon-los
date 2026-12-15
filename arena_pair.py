"""Optional blinded paired review of 20 synthetic windows, outside the 72h ledger."""
import http.client
import json
import random
import sys
import time
from pathlib import Path
if sys.flags.isolated:
    sys.path.insert(0,str(Path(__file__).resolve().parent))
from arena_trial import sample,TRUTH,digest
from arena_observer import evaluate

def ask(port,expected,packet):
    def call(method,path,body=None):
        client=http.client.HTTPConnection('127.0.0.1',port,timeout=18)
        try:
            client.request(method,path,json.dumps(body) if body else None,{'Content-Type':'application/json'})
            response=client.getresponse()
            if response.status!=200:raise ValueError('model status')
            return json.loads(response.read(262144))
        finally:client.close()
    model=call('GET','/v1/models')['data'][0]['id']
    if Path(model).name!=expected:raise ValueError('identity')
    prompt=('Classify each independent synthetic ticket window as review (1) or ordinary (0). '
            'Check response errors, delay, evidence completeness, recording consistency, observer cadence '
            'and state transitions new to working to done to new. Return one vote per row in input order. '
            'Use only these observations.')
    schema=dict(type='object',additionalProperties=False,required=['votes'],
                properties={'votes':dict(type='array',minItems=len(packet),maxItems=len(packet),
                                         items=dict(type='integer',enum=[0,1]))})
    t=time.perf_counter()
    res=call('POST','/v1/chat/completions',dict(model=model,temperature=0,seed=152,max_tokens=900,reasoning_effort='low',
        messages=[dict(role='system',content=prompt),dict(role='user',content=json.dumps(packet))],
        response_format=dict(type='json_schema',json_schema=dict(name='windows',strict=True,schema=schema))))
    elapsed=time.perf_counter()-t
    if Path(res.get('model','')).name!=expected:raise ValueError('returned identity')
    votes=json.loads(res['choices'][0]['message']['content'])['votes']
    if len(votes)!=len(packet) or any(type(v)!=int or v not in (0,1) for v in votes):raise ValueError('votes')
    return dict(model=expected,votes=votes,seconds=elapsed,tokens=res.get('usage',{}).get('total_tokens'))

def paired(folder):
    folder.mkdir(parents=True,exist_ok=False)
    rng=random.Random(995)
    order=list(range(1,21))
    rng.shuffle(order)
    packet=[sample(k,rng) for k in order]
    for x in packet:del x['votes']
    (folder/'input').write_text(json.dumps(packet))
    (folder/'sealed').write_text(json.dumps(order))
    seal=digest(folder/'sealed')
    models=[ask(18772,'bielik-research-q8',packet),ask(8772,'gpt-oss-20b-MXFP4.gguf',packet)]
    results=[]
    for i,x in enumerate(packet):
        observation=dict(x,votes=[m['votes'][i] for m in models])
        results.append([evaluate(observation,v) for v in ('E','F')])
    frozen=folder/'frozen'
    frozen.write_text(json.dumps(dict(models=models,results=results)))
    if digest(folder/'sealed')!=seal:raise ValueError('integrity')
    labels=json.loads((folder/'sealed').read_text())
    predictions=json.loads(frozen.read_text())['results']
    print('frozen',digest(frozen))
    for model in models:print(model)
    for j in (0,1):
        matrix=dict(tp=0,tn=0,fp=0,fn=0,skip=0)
        for k,r in zip(labels,predictions,strict=True):
            y,v=TRUTH[k-1],r[j][0]
            if k in (13,14) or y<0 or v<0:matrix['skip']+=1
            else:matrix[('t' if y==v else 'f')+('p' if v else 'n')]+=1
        print(('E','F')[j],matrix)

if __name__=='__main__':paired(Path(sys.argv[1]))
