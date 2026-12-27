import importlib.util
import json
import hashlib
from pathlib import Path
import unittest

PATH=Path(__file__).parent/"research"/"r27"/"i204_equal_information.py"
SPEC=importlib.util.spec_from_file_location("i204_equal_information",PATH)
i2=importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(i2)
D="a"*64; G="b"*64

def candidate(cid,check,cost,evidence):
    return dict(candidate_id=cid,check=check,source="synthetic/"+cid,cost_units=cost,evidence_ids=evidence)

def proposal(model,cid,evidence):
    return dict(model=model,candidate_id=cid,evidence_ids=evidence,authority="advisory_only")

class I204EqualInformationTests(unittest.TestCase):
    def record(self,proposals=None,candidates=None,budget=2,**extra):
        args=dict(trial_id="I2.04.01-synthetic",scenario_id="S1",
            source_commit="d98d118827b3cbdcb121fa0d16217d921b51ca31",
            snapshot_sha256=D,graph_sha256=G,budget_units=budget,
            candidates=candidates or [candidate("C1","coverage",1,["E1"]),candidate("C2","process_identity",2,["E1","E2"])],
            proposals=proposals or [proposal("bielik","C2",["E1"]),proposal("gpt-oss","C2",["E2"])])
        args.update(extra); return i2.freeze_record(**args)

    def test_record_is_canonical_blind_and_verifiable(self):
        blob=self.record(); self.assertEqual(blob,i2.canonical(json.loads(blob)))
        record=i2.load_record(blob)
        self.assertEqual(record["record_sha256"],i2.digest({k:v for k,v in record.items() if k!="record_sha256"}))
        self.assertNotIn(b'"truth"',blob); self.assertNotIn(b'"label"',blob)

    def test_equal_information_and_budget(self):
        blob=self.record(); control=i2.select_schedule(blob,"control_equal_information")
        executor=i2.select_schedule(blob,"deterministic_executor")
        self.assertEqual(control["record_sha256"],executor["record_sha256"])
        self.assertEqual(control["budget_units"],executor["budget_units"],2)
        self.assertEqual(control["selected"],["C1"]); self.assertEqual(executor["selected"],["C2"])
        self.assertLessEqual(control["spent_units"],2); self.assertLessEqual(executor["spent_units"],2)

    def test_disagreement_falls_back_to_equal_control(self):
        blob=self.record(proposals=[proposal("bielik","C2",["E1"]),proposal("gpt-oss","C1",["E1"])])
        self.assertEqual(i2.select_schedule(blob,"control_equal_information")["selected"],
                         i2.select_schedule(blob,"deterministic_executor")["selected"])

    def test_tampering_is_rejected(self):
        raw=json.loads(self.record()); raw["budget_units"]=99
        with self.assertRaises(i2.ContractError): i2.load_record(i2.canonical(raw))
        with self.assertRaises(i2.ContractError): i2.load_record(json.dumps(raw,indent=2).encode())

    def test_outcome_leakage_is_rejected(self):
        cases=[dict(candidates=[dict(candidate("C1","coverage",1,["E1"]),truth=True)]),
               dict(proposals=[dict(proposal("bielik","C1",["E1"]),label="useful"),proposal("gpt-oss","C1",["E1"])])]
        for patch in cases:
            with self.subTest(patch=patch),self.assertRaises(i2.ContractError): self.record(**patch)

    def test_invalid_references_and_authority_are_rejected(self):
        bad=[[proposal("bielik","C9",["E1"]),proposal("gpt-oss","C2",["E2"])],
             [proposal("bielik","C2",["E9"]),proposal("gpt-oss","C2",["E2"])],
             [dict(proposal("bielik","C2",["E1"]),authority="execute"),proposal("gpt-oss","C2",["E2"])]]
        for proposals in bad:
            with self.subTest(proposals=proposals),self.assertRaises(i2.ContractError): self.record(proposals=proposals)

    def test_reader_called_once_per_selected_candidate(self):
        blob=self.record(); calls=[]
        def reader(item): calls.append(item["candidate_id"]); return dict(status="observed",evidence_sha256="c"*64)
        result=i2.execute_read_only(blob,"deterministic_executor",reader,expected_blob_sha256=hashlib.sha256(blob).hexdigest(),expected_budget_units=2)
        self.assertEqual(calls,["C2"]); self.assertEqual(result["observations"][0]["status"],"observed")
        self.assertRegex(result["result_sha256"],r"^[0-9a-f]{64}$")

    def test_reader_failure_is_explicit_without_retry(self):
        blob=self.record(); calls=[]
        def reader(item): calls.append(item["candidate_id"]); raise OSError("synthetic")
        result=i2.execute_read_only(blob,"deterministic_executor",reader,expected_blob_sha256=hashlib.sha256(blob).hexdigest(),expected_budget_units=2)
        self.assertEqual(calls,["C2"])
        self.assertEqual(result["observations"],[dict(candidate_id="C2",status="unavailable",evidence_sha256=None,error="OSError")])

    def test_candidate_schema_and_input_bytes_remain_closed(self):
        blob=self.record()
        bad=[candidate("C1","execute",1,["E1"]),
             candidate("C1","coverage",True,["E1"]),
             candidate("C1","coverage",1,["E1","E1"])]
        for item in bad:
            with self.subTest(item=item),self.assertRaises(i2.ContractError):
                self.record(candidates=[item])
        original=bytes(blob)
        def reader(item):
            item["source"]="mutated-by-adapter"
            return dict(status="observed",evidence_sha256="d"*64)
        i2.execute_read_only(blob,"deterministic_executor",reader,expected_blob_sha256=hashlib.sha256(blob).hexdigest(),expected_budget_units=2)
        self.assertEqual(blob,original)
        self.assertNotIn(b"mutated-by-adapter",blob)
    def test_boolean_and_zero_cost_do_not_pass_as_budget(self):
        for budget in (True,0,-1):
            with self.subTest(budget=budget),self.assertRaises(i2.ContractError): self.record(budget=budget)

    def test_unknown_arm_and_non_callable_reader_are_rejected(self):
        blob=self.record()
        with self.assertRaises(i2.ContractError): i2.select_schedule(blob,"ai_decides")
        with self.assertRaises(i2.ContractError): i2.execute_read_only(blob,"deterministic_executor",None,expected_blob_sha256=hashlib.sha256(blob).hexdigest(),expected_budget_units=2)

class I204ExternalAnchorTests(unittest.TestCase):
    record=I204EqualInformationTests.record
    def test_external_anchor_rejects_rehashed_record(self):
        import hashlib
        blob=self.record(); pin=hashlib.sha256(blob).hexdigest(); calls=[]
        def reader(item):
            calls.append(item['candidate_id']); return dict(status='observed',evidence_sha256=D)
        raw=json.loads(blob);raw['budget_units']=99;raw.pop('record_sha256');raw['record_sha256']=i2.digest(raw)
        forged=i2.canonical(raw)
        self.assertEqual(i2.load_record(forged)['budget_units'],99)
        for arm in i2.ARMS:
            with self.assertRaises(i2.ContractError): i2.anchored_execute(forged,arm,reader,expected_blob_sha256=pin,expected_budget_units=2)
            with self.assertRaises(i2.ContractError): i2.anchored_execute(blob,arm,reader,expected_blob_sha256=pin,expected_budget_units=99)
        for entry in (i2.execute_read_only,i2.anchored_execute):
            with self.assertRaises(i2.ContractError): entry(blob,i2.ARMS[0],reader)
            with self.assertRaises(i2.ContractError): entry(forged,i2.ARMS[0],reader,expected_blob_sha256=pin,expected_budget_units=2)
        self.assertEqual(calls,[])
        for arm in i2.ARMS:
            result=i2.anchored_execute(blob,arm,reader,expected_blob_sha256=pin,expected_budget_units=2)
            self.assertEqual(result['schedule']['budget_units'],2)
        self.assertEqual(calls,['C1','C2'])

class I204ManifestTests(unittest.TestCase):
    record=I204EqualInformationTests.record
    def test_manifest_substitution_and_scenario_binding(self):
        blob=self.record(); calls=[]
        def reader(item):
            calls.append(item['candidate_id']); return dict(status='observed',evidence_sha256=D)
        entry=dict(trial_id='I2.04.01-synthetic',scenario_id='S1',blob_sha256=hashlib.sha256(blob).hexdigest(),budget_units=2)
        manifest=i2.canonical([entry]); pin=hashlib.sha256(manifest).hexdigest()
        executor=i2.AnchoredExecutor(manifest,pin,reader)
        forged=self.record(budget=99)
        forged_manifest=i2.canonical([dict(entry,blob_sha256=hashlib.sha256(forged).hexdigest(),budget_units=99)])
        with self.assertRaises(i2.ContractError): i2.AnchoredExecutor(forged_manifest,pin,reader)
        with self.assertRaises(i2.ContractError): executor.execute(entry['trial_id'],'S1',forged,i2.ARMS[0])
        with self.assertRaises(i2.ContractError): executor.execute(entry['trial_id'],'S2',blob,i2.ARMS[0])
        wrong=i2.canonical([dict(entry,scenario_id='S2')])
        wrong_executor=i2.AnchoredExecutor(wrong,hashlib.sha256(wrong).hexdigest(),reader)
        with self.assertRaises(i2.ContractError): wrong_executor.execute(entry['trial_id'],'S2',blob,i2.ARMS[0])
        self.assertEqual(calls,[])
        for arm in i2.ARMS: executor.execute(entry['trial_id'],'S1',blob,arm)
        self.assertEqual(calls,['C1','C2'])

class I204ReplayTests(unittest.TestCase):
    record=I204EqualInformationTests.record
    def executor(self,reader):
        blob=self.record(); manifest=i2.canonical([dict(trial_id='I2.04.01-synthetic',scenario_id='S1',blob_sha256=hashlib.sha256(blob).hexdigest(),budget_units=2)])
        return blob,i2.AnchoredExecutor(manifest,hashlib.sha256(manifest).hexdigest(),reader)
    def test_replay_and_failure_consume_budget(self):
        calls=[]
        def reader(item):
            calls.append(item['candidate_id']); raise OSError('synthetic')
        blob,executor=self.executor(reader)
        for arm in i2.ARMS:
            result=executor.execute('I2.04.01-synthetic','S1',blob,arm)
            self.assertEqual(result['observations'][0]['status'],'unavailable')
            with self.assertRaisesRegex(i2.ContractError,'replay'): executor.execute('I2.04.01-synthetic','S1',blob,arm)
        self.assertEqual(calls,['C1','C2'])
        self.assertEqual(executor._reserved_units,4)
        self.assertEqual(executor._limit_units,4)
    def test_concurrent_replay(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        calls=[]; barrier=Barrier(16)
        def reader(item):
            calls.append(item['candidate_id']); return dict(status='observed',evidence_sha256=D)
        blob,executor=self.executor(reader)
        def attempt(_):
            barrier.wait()
            try:
                executor.execute('I2.04.01-synthetic','S1',blob,i2.ARMS[0]); return 'pass'
            except i2.ContractError: return 'reject'
        with ThreadPoolExecutor(max_workers=16) as pool: results=list(pool.map(attempt,range(16)))
        self.assertEqual(results.count('pass'),1)
        self.assertEqual(results.count('reject'),15)
        self.assertEqual(calls,['C1'])
        self.assertEqual(executor._reserved_units,2)

class I204DurableTests(unittest.TestCase):
    record=I204EqualInformationTests.record
    def test_restart_and_missing_ledger(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'ledger.db'; blob=self.record(); calls=[]
            manifest=i2.canonical([dict(trial_id='I2.04.01-synthetic',scenario_id='S1',blob_sha256=hashlib.sha256(blob).hexdigest(),budget_units=2)])
            pin=hashlib.sha256(manifest).hexdigest()
            def reader(item):
                calls.append(item['candidate_id']); raise OSError('synthetic')
            def attempt(arm): return i2.DurableExecutor(manifest,pin,reader,path).execute('I2.04.01-synthetic','S1',blob,arm)
            with self.assertRaises(i2.ContractError): attempt(i2.ARMS[0])
            i2.DurableExecutor.provision(path,pin,4)
            attempt(i2.ARMS[0])
            with self.assertRaises(i2.ContractError): attempt(i2.ARMS[0])
            attempt(i2.ARMS[1])
            with self.assertRaises(i2.ContractError): attempt(i2.ARMS[1])
            self.assertEqual(calls,['C1','C2'])
            with self.assertRaises(FileExistsError): i2.DurableExecutor.provision(path,pin,4)
            path.unlink()
            with self.assertRaises(i2.ContractError): attempt(i2.ARMS[0])
            self.assertFalse(path.exists())

class I204MonotonicTests(unittest.TestCase):
    record=I204EqualInformationTests.record
    def test_single_domain_rollback_and_missing_witness(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            ledger=Path(tmp)/'ledger.db'; witness=Path(tmp)/'witness.db'; blob=self.record(); calls=[]
            manifest=i2.canonical([dict(trial_id='I2.04.01-synthetic',scenario_id='S1',blob_sha256=hashlib.sha256(blob).hexdigest(),budget_units=2)])
            pin=hashlib.sha256(manifest).hexdigest()
            for path in (ledger,witness): i2.DurableExecutor.provision(path,pin,4)
            old_ledger=ledger.read_bytes(); old_witness=witness.read_bytes()
            def reader(item):
                calls.append(item['candidate_id']); return dict(status='observed',evidence_sha256=D)
            def attempt(arm): return i2.MonotonicExecutor(manifest,pin,reader,ledger,witness).execute('I2.04.01-synthetic','S1',blob,arm)
            attempt(i2.ARMS[0]); new_ledger=ledger.read_bytes(); new_witness=witness.read_bytes()
            ledger.write_bytes(old_ledger)
            with self.assertRaisesRegex(i2.ContractError,'monotonic divergence'): attempt(i2.ARMS[0])
            ledger.write_bytes(new_ledger); witness.write_bytes(old_witness)
            with self.assertRaisesRegex(i2.ContractError,'monotonic divergence'): attempt(i2.ARMS[1])
            witness.unlink()
            with self.assertRaises(i2.ContractError): attempt(i2.ARMS[1])
            witness.write_bytes(new_witness); attempt(i2.ARMS[1])
            self.assertEqual(calls,['C1','C2'])
            # Negative control: simultaneous rollback of both domains is not protected.
            ledger.write_bytes(old_ledger); witness.write_bytes(old_witness); attempt(i2.ARMS[0])
            self.assertEqual(calls,['C1','C2','C1'])

class I204PacketTests(unittest.TestCase):
    record=I204EqualInformationTests.record
    def test_material_binding(self):
        blob=self.record(); pin=hashlib.sha256(blob).hexdigest(); arm=i2.ARMS[0]
        material=dict(source='synthetic/C1',locator='fixture/event/1',facts=[dict(event_id=7040)])
        result=i2.execute_read_only(blob,arm,lambda _:dict(status='observed',evidence_sha256=i2.digest(material)),expected_blob_sha256=pin,expected_budget_units=2)
        def packet(artifacts): return i2.evidence_packet(blob,arm,result,artifacts,expected_blob_sha256=pin,expected_budget_units=2)
        self.assertEqual(packet({'C1':material})['evidence'][0]['locator'],'fixture/event/1')
        self.assertFalse(packet({'C1':material})['causal_certification'])
        for bad in ({},{'C1':dict(material,locator='forged')},{'C1':material,'C2':material}):
            with self.assertRaises(i2.ContractError): packet(bad)

class I204InterpretationTests(unittest.TestCase):
    def test_grounded_selection(self):
        core=dict(evidence=[dict(candidate_id='C1',facts=[dict(event_id=7040)],source='System',locator='fixture/1',evidence_sha256=D)],unavailable=['C2'],causal_certification=False)
        pin=i2.digest(core); packet=dict(core,packet_sha256=pin)
        ref=dict(candidate_id='C1',fact_index=0)
        def run(reply): return i2.interpret_packet(packet,lambda _:reply,expected_packet_sha256=pin)
        result=run(dict(ordered_facts=[ref]))
        self.assertEqual(result['claims'][0]['locator'],'fixture/1')
        self.assertEqual(result['unavailable'],['C2'])
        for bad in ([],[ref,ref],[dict(ref,fact_index=1)],[dict(ref,fact_index=True)]):
            with self.assertRaises(i2.ContractError): run(dict(ordered_facts=bad))
        with self.assertRaises(i2.ContractError): run(dict(ordered_facts=[ref],cause='attack'))

class I204NarrativeTests(unittest.TestCase):
    def test_semantic_binding(self):
        core=dict(evidence=[dict(candidate_id='C1',facts=[dict(event_id=7040,service='BITS',operation='start type changed'),dict(event_id=4799,operation='local group enumeration')],source='synthetic',locator='fixture/1',evidence_sha256=D)],unavailable=[],causal_certification=False)
        pin=i2.digest(core); packet=dict(core,packet_sha256=pin)
        opts=i2.narrative_options(packet); rows=[dict(fact=k,sentence=v['variants'][0]) for k,v in opts.items()]
        def run(r): return i2.validate_narrative(packet,dict(sentences=r),expected_packet_sha256=pin)
        self.assertEqual(len(run(rows)['sentences']),2)
        for bad in ([dict(rows[0],sentence='Attack confirmed'),rows[1]],[dict(rows[0],sentence=rows[1]['sentence']),rows[1]],rows[:1],[rows[0],rows[0]]):
            with self.assertRaises(i2.ContractError): run(bad)

class I204XmlTests(unittest.TestCase):
    def test_scm(self):
        xml="<Event xmlns='http://schemas.microsoft.com/win/2004/08/events/event'><System><Provider Name='Service Control Manager'/><EventID>7040</EventID><Channel>System</Channel><EventRecordID>1</EventRecordID><Execution ProcessID='2224'/><TimeCreated SystemTime='2026-01-01T00:00:00Z'/></System><EventData><Data Name='param1'>BITS</Data><Data Name='param2'>auto</Data><Data Name='param3'>demand</Data><Data Name='param4'>BITS</Data></EventData></Event>"
        f=i2.extract_scm7040(xml)
        self.assertEqual((f['service'],f['old_start'],f['new_start'],f['provider_execution_pid'],f['initiator']),('BITS','auto','demand',2224,None))
        for bad in (xml.replace('7040','7041'),xml.replace('param4','param3'),xml.replace('System</Channel>','Security</Channel>'),'<!DOCTYPE x>'+xml):
            with self.assertRaises(i2.ContractError): i2.extract_scm7040(bad)


class I204MultisourceTests(unittest.TestCase):
    def event(self,event_id,record,utc,data='',channel='Microsoft-Windows-Bits-Client/Operational',
              provider='Microsoft-Windows-Bits-Client',pid=100,activity=None):
        corr=f"<Correlation ActivityID='{activity}'/>" if activity else ''
        version={3:3,16403:0,4:1,59:1,60:1}.get(event_id,0)
        return (f"<Event xmlns='http://schemas.microsoft.com/win/2004/08/events/event'><System>"
                f"<Provider Name='{provider}'/><EventID>{event_id}</EventID><Version>{version}</Version><Channel>{channel}</Channel>"
                f"<EventRecordID>{record}</EventRecordID><Execution ProcessID='{pid}'/>"
                f"<TimeCreated SystemTime='{utc}'/>{corr}</System><EventData>{data}</EventData></Event>")

    def bits(self,event_id,record,utc,data='',pid=100,activity=None):
        return i2.extract_bits_event(self.event(event_id,record,utc,data,pid=pid,activity=activity))

    def security(self,record,utc,pid):
        data=f"<Data Name='CallerProcessId'>0x{pid:x}</Data><Data Name='CallerProcessName'>svchost.exe</Data><Data Name='TargetSid'>S-1-5-32-544</Data><Data Name='SubjectLogonId'>0x3e7</Data>"
        return i2.extract_security4799(self.event(4799,record,utc,data,channel='Security',
            provider='Microsoft-Windows-Security-Auditing',pid=4))

    def scm(self,record,utc):
        return dict(event_id=7040,channel='System',record_id=record,utc=utc,
                    provider='Service Control Manager',service='BITS',initiator=None,xml_sha256=D)

    def test_exact_identifiers_create_typed_edges(self):
        job='{job-a}'; transfer='{transfer-a}'; start='12345'
        events=[
            self.bits(3,10,'2026-01-01T00:00:00Z',f"<Data Name='jobId'>{job}</Data><Data Name='ClientProcessStartKey'>{start}</Data>",activity='{activity-a}'),
            self.bits(16403,11,'2026-01-01T00:00:01Z',f"<Data Name='jobId'>{job}</Data><Data Name='ClientProcessStartKey'>{start}</Data>",activity='{activity-a}'),
            self.bits(59,12,'2026-01-01T00:00:02Z',f"<Data Name='Id'>{job}</Data><Data Name='transferId'>{transfer}</Data>"),
            self.bits(60,13,'2026-01-01T00:00:03Z',f"<Data Name='Id'>{job}</Data><Data Name='transferId'>{transfer}</Data>"),
            self.bits(4,14,'2026-01-01T00:00:04Z',f"<Data Name='jobId'>{job}</Data>")]
        graph=i2.build_multisource_graph(events)
        relations=[x['relation'] for x in graph['structural_edges']]
        self.assertEqual(relations.count('same_job_id'),4)
        self.assertEqual(relations.count('same_transfer_id'),1)
        self.assertEqual(relations.count('same_client_process_start_key'),1)
        self.assertEqual(relations.count('same_activity_id'),1)
        self.assertEqual(graph['temporal_edges'],[])
        self.assertFalse(graph['causal_certification'])

    def test_changed_job_breaks_only_job_join(self):
        a=self.bits(59,1,'2026-01-01T00:00:00Z',"<Data Name='Id'>A</Data><Data Name='transferId'>T</Data>")
        b=self.bits(60,2,'2026-01-01T00:00:01Z',"<Data Name='Id'>B</Data><Data Name='transferId'>T</Data>")
        graph=i2.build_multisource_graph([a,b])
        self.assertEqual([x['relation'] for x in graph['structural_edges']],[])

    def test_pid_time_is_weak_and_never_structural(self):
        bits=self.bits(3,1,'2026-01-01T00:00:00Z',pid=61920)
        security=self.security(2,'2026-01-01T00:00:00.500000Z',61920)
        graph=i2.build_multisource_graph([bits,security])
        self.assertEqual(graph['structural_edges'],[])
        self.assertEqual(len(graph['associations']),1)
        self.assertFalse(graph['associations'][0]['certified_identity'])
        far=self.security(3,'2026-01-01T00:01:00Z',61920)
        self.assertEqual(i2.build_multisource_graph([bits,far])['associations'],[])

    def test_time_proximity_and_scm_do_not_create_edge(self):
        bits=self.bits(306,1,'2026-01-01T00:00:00Z')
        scm=self.scm(2,'2026-01-01T00:00:00.010000Z')
        graph=i2.build_multisource_graph([bits,scm])
        self.assertEqual(graph['structural_edges'],[])
        opts=i2.reconstruction_options(graph)
        self.assertTrue(any(x['relation']=='no_supported_identity' for x in opts.values()))
        self.assertTrue(any('inicjator pozostaje nieustalony' in x['sentence'] for x in opts.values()))

    def test_duplicate_nodes_and_unsafe_xml_fail_closed(self):
        event=self.bits(3,1,'2026-01-01T00:00:00Z')
        with self.assertRaises(i2.ContractError): i2.build_multisource_graph([event,event])
        xml=self.event(3,1,'2026-01-01T00:00:00Z',"<Data Name='jobId'>A</Data><Data Name='jobId'>B</Data>")
        with self.assertRaises(i2.ContractError): i2.extract_bits_event(xml)
        with self.assertRaises(i2.ContractError): i2.extract_bits_event('<!DOCTYPE x>'+self.event(3,1,'2026-01-01T00:00:00Z'))

    def test_models_can_order_but_not_invent_claims(self):
        events=[self.bits(3,1,'2026-01-01T00:00:00Z',"<Data Name='jobId'>A</Data>"),
                self.bits(4,2,'2026-01-01T00:00:01Z',"<Data Name='jobId'>A</Data>"),
                self.scm(3,'2026-01-01T00:00:02Z')]
        graph=i2.build_multisource_graph(events); keys=list(i2.reconstruction_options(graph))
        result=i2.consensus_reconstruction(graph,{'bielik':{'ordered_claims':keys},
            'gpt-oss':{'ordered_claims':list(reversed(keys))}})
        self.assertFalse(result['model_order_consensus'])
        self.assertFalse(result['causal_certification'])
        self.assertTrue(any('inicjator pozostaje nieustalony' in x for x in result['report']['sentences']))
        with self.assertRaises(i2.ContractError):
            i2.validate_reconstruction(graph,{'ordered_claims':keys+['ATTACK']})

    def test_missing_source_stays_limitation_not_zero(self):
        graph=i2.build_multisource_graph([self.bits(3,1,'2026-01-01T00:00:00Z')])
        self.assertIn('missing_source_is_not_zero',graph['limitations'])
        self.assertEqual(graph['structural_edges'],[])
        self.assertEqual(i2.reconstruction_options(graph),{})

class I204SchemaFalsificationTests(unittest.TestCase):
    def xml(self, eid, rid, version, fields, *, security=False, activity=None, time=None):
        provider = 'Microsoft-Windows-Security-Auditing' if security else 'Microsoft-Windows-Bits-Client'
        channel = 'Security' if security else 'Microsoft-Windows-Bits-Client/Operational'
        correlation = f"<Correlation ActivityID='{activity}'/>" if activity else ''
        data = ''.join(f"<Data Name='{k}'>{v}</Data>" for k,v in fields.items())
        time = time or f"2026-01-01T00:00:{rid:02d}.0000001Z"
        return (f"<Event xmlns='http://schemas.microsoft.com/win/2004/08/events/event'><System>"
                f"<Provider Name='{provider}'/><EventID>{eid}</EventID><Version>{version}</Version>"
                f"<Channel>{channel}</Channel><EventRecordID>{rid}</EventRecordID>"
                f"<Execution ProcessID='100'/><TimeCreated SystemTime='{time}'/>{correlation}"
                f"</System><EventData>{data}</EventData></Event>")

    def test_real_schema_alias_and_report(self):
        rows = [(3,3,dict(jobId='J')), (16403,0,dict(jobId='J')),
                (59,1,dict(Id='J',transferId='T',bytesTotal=40,bytesTransferred=0)),
                (60,1,dict(Id='J',transferId='T',bytesTotal=40,bytesTransferred=40,hr=0)),
                (4,1,dict(jobId='J',bytesTransferred=40))]
        events = [i2.extract_bits_event(self.xml(e,n,v,f)) for n,(e,v,f) in enumerate(rows,1)]
        graph = i2.build_multisource_graph(events)
        self.assertEqual([x['job_id'] for x in events], ['j']*5)
        # Independent reference: equality groups counted directly from fixture, not extractor.
        expected = {('same_job_id', n, n+1) for n in range(1,5)} | {('same_transfer_id',3,4)}
        actual = {(e['relation'],int(e['source'].rsplit(':',1)[1]),int(e['target'].rsplit(':',1)[1])) for e in graph['structural_edges']}
        self.assertEqual(actual, expected)
        self.assertTrue(any(x['relation']=='reported_transfer_complete' for x in i2.reconstruction_options(graph).values()))
        events[3]['hr']=1
        self.assertFalse(any(x['relation']=='reported_transfer_complete' for x in i2.reconstruction_options(i2.build_multisource_graph(events)).values()))

    def test_alias_not_generic_and_unknown_version(self):
        for eid,ver,fields in [(59,1,dict(jobId='J')), (59,1,dict(Id='J',jobId='K')),
                               (60,99,dict(Id='J')), (3,3,dict(Id='J'))]:
            with self.subTest(eid=eid,ver=ver,fields=fields):
                with self.assertRaises(i2.ContractError):
                    i2.extract_bits_event(self.xml(eid,1,ver,fields))
        e=i2.extract_bits_event(self.xml(306,1,0,dict(Id='J')))
        self.assertIsNone(e['job_id'])

    def test_activity_provider_scope_and_renderer(self):
        bits=i2.extract_bits_event(self.xml(3,1,3,dict(jobId='J'),activity='A'))
        sec=[i2.extract_security4799(self.xml(4799,n,0,{},security=True,activity='A')) for n in (2,3)]
        graph=i2.build_multisource_graph([bits]+sec)
        edges=graph['structural_edges']
        self.assertEqual(len(edges),1)
        self.assertTrue(edges[0]['source'].startswith('Security:'))
        options=i2.reconstruction_options(graph)
        self.assertTrue(any('Security' in x['sentence'] and 'BITS' not in x['sentence'] for x in options.values()))

    def test_xml_digest_binding(self):
        a=i2.extract_bits_event(self.xml(3,1,3,dict(jobId='J',unused='x')))
        b=i2.extract_bits_event(self.xml(3,1,3,dict(jobId='J',unused='y')))
        ga=i2.build_multisource_graph([a]); gb=i2.build_multisource_graph([b])
        self.assertNotEqual(ga['graph_sha256'],gb['graph_sha256'])
        self.assertEqual(ga['nodes'][0]['xml_sha256'],a['xml_sha256'])
        with self.assertRaises(i2.ContractError):
            i2.build_multisource_graph([dict(a,xml_sha256='bad')])


class I204TransferIsolationTests(unittest.TestCase):
    xml=I204SchemaFalsificationTests.xml
    def event(self,eid,rid,job,transfer,**extra):
        fields=dict(Id=job,transferId=transfer,bytesTotal=40,bytesTransferred=0 if eid==59 else 40)
        if eid==60: fields['hr']=0
        fields.update(extra)
        utc=fields.pop('_utc',None)
        return self.xml(eid,rid,1,fields,time=utc)

    def options(self,xml):
        graph=i2.build_multisource_graph([i2.extract_bits_event(x) for x in xml])
        return graph, [c for c in i2.reconstruction_options(graph).values() if c['relation']=='reported_transfer_complete']

    def test_isolate_reused_transfer_id_across_jobs(self):
        rows=[self.event(59,1,'A','T'),self.event(59,2,'B','T'),
              self.event(60,3,'A','T'),self.event(60,4,'B','T')]
        graph,claims=self.options(rows)
        edges=[e for e in graph['structural_edges'] if e['relation']=='same_transfer_id']
        self.assertEqual({(int(e['source'].rsplit(':',1)[1]),int(e['target'].rsplit(':',1)[1])) for e in edges},{(1,3),(2,4)})
        self.assertEqual(len(claims),2)

    def test_generation_conflict_blocks_job_and_transfer(self):
        rows=[self.xml(3,1,3,dict(jobId='J')),self.event(59,2,'J','T'),
              self.xml(3,3,3,dict(jobId='J')),self.event(60,4,'J','T')]
        graph,claims=self.options(rows)
        self.assertFalse(any(e['relation'] in ('same_job_id','same_transfer_id') for e in graph['structural_edges']))
        self.assertEqual(claims,[])

    def test_conflicting_transfer_metadata(self):
        base=self.event(59,1,'J','T',url='https://example.invalid/a',name='a',fileLength=40)
        for kwargs in (dict(url='https://example.invalid/b'),dict(name='b'),dict(fileLength=41),
                       dict(bytesTransferred=39),dict(bytesTotal=41),dict(hr=1)):
            with self.subTest(kwargs=kwargs):
                f=dict(url='https://example.invalid/a',name='a',fileLength=40); f.update(kwargs)
                self.assertEqual(self.options([base,self.event(60,2,'J','T',**f)])[1],[])
        self.assertEqual(self.options([self.event(59,1,'J','T',bytesTransferred=41),self.event(60,2,'J','T')])[1],[])

    def test_exact_time_and_duplicate_end(self):
        a=self.event(59,2,'J','T',_utc='2026-01-01T00:00:00.0000001Z')
        b=self.event(60,1,'J','T',_utc='2026-01-01T00:00:00.0000002Z')
        self.assertEqual(len(self.options([b,a])[1]),1)
        self.assertEqual(self.options([a,b,self.event(60,3,'J','T')])[1],[])
        c=self.event(60,3,'J','T',_utc='2026-01-01T00:00:00.0000001Z')
        self.assertEqual(self.options([a,c])[1],[])


    def test_reference_permutations_and_model_boundary(self):
        import itertools
        # The reference is fixture truth, fixed before running the implementation.
        scenarios=[
            ([self.event(59,1,'A','T'),self.event(60,2,'A','T')], {(1,2)}),
            ([self.event(59,1,'A','T'),self.event(60,2,'B','T')], set()),
            ([self.event(59,1,'A','T'),self.event(60,2,'A','T',hr=1)], set()),
            ([self.event(59,1,'A','T'),self.event(59,2,'B','T'),self.event(60,3,'A','T'),self.event(60,4,'B','T')], {(1,3),(2,4)}),
            ([self.event(59,1,'A','T'),self.event(60,2,'A','T'),self.event(60,3,'A','T')], set()),
        ]
        for rows,expected in scenarios:
            for perm in itertools.permutations(rows):
                graph,claims=self.options(list(perm))
                actual={tuple(int(n.rsplit(':',1)[1]) for n in c['evidence_nodes']) for c in claims}
                self.assertEqual(actual,expected)
                keys=list(i2.reconstruction_options(graph))
                # Simulated model outputs: shared invented claim is rejected.
                with self.assertRaises(i2.ContractError):
                    i2.consensus_reconstruction(graph,{m:{'ordered_claims':keys+['INVENTED_EFFECT']} for m in i2.MODELS})
                result=i2.consensus_reconstruction(graph,{'bielik':{'ordered_claims':keys},'gpt-oss':{'ordered_claims':list(reversed(keys))}})
                self.assertFalse(result['causal_certification'])

    def test_actual_synthetic_artifact_bytes_separate_from_report(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'synthetic.bin'
            expected='ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'
            path.write_bytes(b'abc')
            result=i2.compare_artifact_bytes(path.read_bytes(),expected_sha256=expected,expected_size=3)
            self.assertEqual(result['status'],'CONTENT_MATCH')
            self.assertFalse(result['causal_certification'])
            path.write_bytes(b'abd')
            self.assertEqual(i2.compare_artifact_bytes(path.read_bytes(),expected_sha256=expected,expected_size=3)['status'],'CONTENT_MISMATCH')
            self.assertEqual(i2.compare_artifact_bytes(None,expected_sha256=expected,expected_size=3)['status'],'UNAVAILABLE')

if __name__=="__main__": unittest.main()
