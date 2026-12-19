import sys,json,sqlite3,pathlib,hashlib,collections,statistics,random,time,math,shutil,zipfile,importlib.util
root=pathlib.Path(sys.argv[1])
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(x):return hashlib.sha256(canon(x)).hexdigest()
def filehash(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(n):return json.loads((root/n).read_bytes())
def write(n,o):(root/n).write_bytes(canon(o))
def rows(fn,sql='SELECT * FROM state',args=()):
    c=sqlite3.connect((root/fn).as_uri()+'?mode=ro',uri=True);c.row_factory=sqlite3.Row
    try:return [dict(r) for r in c.execute(sql,args)]
    finally:c.close()
p=read('prereg.json');truth=read('oracle-private.json')
assert sha(truth)==p['oracle_sha'] and filehash(root/'protocol.py')==p['script_sha256']
assert len(truth)==p['n']==200
assert collections.Counter(x['arm'] for x in truth)==p['allocation']
fx=rows('work.sqlite','SELECT * FROM effects')
lin=rows('lineage.sqlite','SELECT * FROM commits')
rc=rows('gateway.sqlite','SELECT * FROM receipts')
auth=rows('authority.sqlite','SELECT * FROM consumed')
states=rows('work.sqlite','SELECT * FROM state')
F={(r['caseid'],r['step']):r for r in fx};L={(r['caseid'],r['step']):r for r in lin};R={r['rid']:r for r in rc};A={(r['caseid'],r['step']):r for r in auth};S={r['caseid']:r for r in states}
assert len(F)==len(fx)==len(L)==len(lin)==464
assert len(R)==len(rc)==333 and len(A)==len(auth)==232
assert len(S)==265
for r in rc:
    raw=json.loads(r['response']);req=json.loads(r['request'])
    assert raw['model']==r['model']==req['model']=='bielik-research-q8'
    assert json.loads(raw['choices'][0]['message']['content'])['pick']==r['action']
    assert r['t_start']<=r['t_end']
def evolve(s,a):
    nxt=dict(s);nxt['step']+=1;nxt['last']=a;nxt['total']+=s['scores'][a];nxt['scores']=[(v*3+13*(i+1)+7*a)%97+1 for i,v in enumerate(s['scores'])]
    return nxt
def checkeffect(s,a):
    k=(s['caseid'],s['step']);f=F[k];l=L[k];nxt=evolve(s,a)
    assert l['context']==f['before_hash']==sha(s) and l['action']==f['action']==a
    assert f['after_hash']==sha(nxt) and f['total']==nxt['total'] and f['t']==l['t']
    return nxt
counts=collections.Counter();model_latency=[];commit_delay=[];pids=set();matched_steps=0;matched_episodes=0;live_agrees_steps=0;live_agrees_episodes=0
for x in truth:
    cid=x['caseid'];mode=x['arm'];s={'caseid':cid,'step':0,'scores':x['scores'],'total':0,'last':-1}
    matches=[]
    for j in range(2):
        k=cid,j;l=L[k];a=l['action'];pids.add(l['actor_pid'])
        rr=R.get(l['receipt']);g=A.get(k)
        if mode=='live':
            assert rr is not None and g is not None
            assert (rr['caseid'],rr['step'],rr['context'],rr['action'])==(cid,j,sha(s),a)
            assert (g['rid'],g['context'],g['action'])==(rr['rid'],sha(s),a)
            assert rr['t_end']<=g['t']<=l['t']
            matches.append(a==max(range(4),key=lambda j:s['scores'][j]))
            model_latency.append((rr['t_end']-rr['t_start'])/1e6);commit_delay.append((l['t']-rr['t_end'])/1e6)
        else:
            assert g is None
            if mode in ('rule','decoy','matched_decoy'):assert a==max(range(4),key=lambda j:s['scores'][j])
            if mode=='timer':assert a==j
            if mode=='replay':assert rr is not None and rr['caseid']!=cid and a==(s['last']+2)%4
            if mode=='matched_decoy':
                assert rr['caseid']==cid and rr['step']==j and rr['context']==sha(s)
                matches.append(rr['action']==a)
        s=checkeffect(s,a)
        counts[mode]+=1
    if mode=='live':
        live_agrees_steps+=sum(matches);live_agrees_episodes+=all(matches)
    if mode=='matched_decoy':
        matched_steps+=sum(matches);matched_episodes+=all(matches)
    ss=dict(S[cid]);ss['scores']=json.loads(ss['scores']);assert s==ss
inter=read('interventions.json');assert len(inter)==32
for x in inter:
    cids=x['cases'];r=R[x['receipt']];assert r['caseid']==cids[0] and r['action']==x['original'] and x['original']!=x['substitute']
    for j,cid in enumerate(cids):
        s=dict(caseid=cid,step=0,scores=x['scores'],total=0,last=-1);a=[x['original'],x['substitute']][j]
        end=checkeffect(s,a);assert end==x['results'][str(j)]
        assert ((cid,0) in A)==(j==0)
    assert x['effect_delta']==x['scores'][x['original']]-x['scores'][x['substitute']]!=0
ids=read('blind-ids.json');assert set(ids)=={x['caseid'] for x in truth}
true={x['caseid']:x['arm']=='live' for x in truth}
sc={}
for arm in ['fixed','adaptive','ablation']:
    raw=read(arm+'-results.json');assert set(x['caseid'] for x in raw)==set(ids)
    fp=sum(not true[x['caseid']] and x['verdict']!='NONLIVE' for x in raw);fn=sum(true[x['caseid']] and x['verdict']!='LIVE' for x in raw)
    sc[arm]={'fp':fp,'fn':fn}
assert sc['fixed']==sc['adaptive']=={'fp':0,'fn':0}
assert sc['ablation']['fp']==matched_episodes and sc['ablation']['fn']==0
# Create a distinct analysis directory without the oracle. Run observer code there with read-only inputs by convention.
blind=root/'blind-replay-verified';blind.mkdir()
for name in ['work.sqlite','gateway.sqlite','lineage.sqlite','authority.sqlite','blind-ids.json']:
    shutil.copyfile(root/name,blind/name);assert filehash(root/name)==filehash(blind/name)
spec=importlib.util.spec_from_file_location('study',root/'protocol.py');m=importlib.util.module_from_spec(spec);sys.dont_write_bytecode=True;spec.loader.exec_module(m)
pr=random.Random(921207);pairs=[]
for i in range(12):
    order=['fixed','adaptive'];pr.shuffle(order);ii=ids.copy();pr.shuffle(ii);pair={'order':order}
    for arm in order:
        records=m.observe(blind,ii,arm)
        assert all(r['verdict']==('LIVE' if true[r['caseid']] else 'NONLIVE') for r in records)
        pair[arm]={'wall_ms':sum(r['wall_ns'] for r in records)/1e6,'cpu_ms':sum(r['cpu_ns'] for r in records)/1e6,'reads':sum(len(r['reads']) for r in records),'bytes':sum(r['bytes'] for r in records),'p99_ms':sorted(r['wall_ns'] for r in records)[197]/1e6}
    pairs.append(pair)
def med(arm,k):return statistics.median(x[arm][k] for x in pairs)
def q(v,p):return sorted(v)[math.ceil(len(v)*p)-1]
audit={'status':'pass','oracle_commitment_and_code_hash':True,'durable_effects':len(fx),'actual_model_responses':len(rc),'authority_consumptions':len(auth),'distinct_actor_pid_values':len(pids),'main_steps':dict(counts),'live_steps_agree_rule':live_agrees_steps,'live_episodes_agree_rule':live_agrees_episodes,'matched_decoy_steps_matching_model_output':matched_steps,'matched_decoy_episodes_matching_both':matched_episodes,'independent_recomputed_errors':sc,'model_inference_ms':{'median':statistics.median(model_latency),'p99':q(model_latency,.99)},'response_to_commit_ms':{'median':statistics.median(commit_delay),'p99':q(commit_delay,.99)},'crossover_12':{'fixed_median_wall_ms':med('fixed','wall_ms'),'adaptive_median_wall_ms':med('adaptive','wall_ms'),'fixed_median_cpu_ms':med('fixed','cpu_ms'),'adaptive_median_cpu_ms':med('adaptive','cpu_ms'),'adaptive_faster_pairs':sum(x['adaptive']['wall_ms']<x['fixed']['wall_ms'] for x in pairs),'fixed_total_reads':pairs[0]['fixed']['reads'],'adaptive_total_reads':pairs[0]['adaptive']['reads'],'fixed_returned_bytes':pairs[0]['fixed']['bytes'],'adaptive_returned_bytes':pairs[0]['adaptive']['bytes'],'median_fixed_p99_ms':med('fixed','p99_ms'),'median_adaptive_p99_ms':med('adaptive','p99_ms')}}
write('crossover.json',pairs);write('independent-audit.json',audit)
# Counterexample: remove a row in a disposable copy. Raw observer cannot certify whether absence is missing telemetry.
target=next(x['caseid'] for x in truth if x['arm']=='live');ap=blind/'authority.sqlite';before=filehash(ap)
c=sqlite3.connect(ap)
try:
    c.execute('DELETE FROM consumed WHERE caseid=? AND step=0',(target,));c.commit()
finally:c.close()
after=filehash(ap);bad=m.observe(blind,[target],'adaptive')[0]['verdict']
assert before!=after and bad=='NONLIVE'
write('loss-control.json',{'raw_verdict':bad,'actual_truth':'LIVE','original_hash':before,'altered_hash':after,'integrity_gated_verdict':'HOLD','scope':'one deliberately removed record in disposable copy; integrity gate computed during audit, not part of measuring primary classifier'})
shutil.copyfile(root/'authority.sqlite',ap);assert filehash(ap)==before
# Keep the verified test copy isolated; archive contains canonical top-level originals only.
(root/'audit.py').write_bytes(pathlib.Path(__file__).read_bytes())
manifest={str(f.relative_to(root)):filehash(f) for f in root.iterdir() if f.is_file()};write('manifest.json',manifest)
zp=root.parent/(root.name+'-evidence.zip')
with zipfile.ZipFile(zp,'w',zipfile.ZIP_DEFLATED) as z:
    for f in sorted(root.iterdir()):
        if f.is_file():z.write(f,f.name)
with zipfile.ZipFile(zp) as z:assert z.testzip() is None;n=len(z.namelist())
print(json.dumps({'audit':audit,'loss_control':read('loss-control.json'),'archive':str(zp),'archive_sha256':filehash(zp),'archive_bytes':zp.stat().st_size,'members':n},ensure_ascii=True),flush=True)
