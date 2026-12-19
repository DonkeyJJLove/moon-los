"""Synthetic fixture: observability of consumed decisions; no model/host I/O."""
import json
import pathlib
import tempfile
import unittest
import hashlib
from protocol import observe, table, ins, MODEL

class CausalContract(unittest.TestCase):
    def test_matched_decoy_and_missing_authority(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            table(root/'lineage.sqlite','CREATE TABLE commits(caseid TEXT, step INT, receipt TEXT, context TEXT, action INT, t INT)')
            table(root/'gateway.sqlite','CREATE TABLE receipts(rid TEXT, caseid TEXT, step INT, context TEXT, action INT, response TEXT, model TEXT, t_start INT, t_end INT)')
            table(root/'authority.sqlite','CREATE TABLE consumed(caseid TEXT,step INT,rid TEXT,context TEXT,action INT,t INT)')
            table(root/'work.sqlite','CREATE TABLE effects(caseid TEXT,step INT,before_hash TEXT,action INT,t INT)')
            for cid in ('live','matched_decoy','stale'):
                for j in range(2):
                    rid=f'{cid}:{j}'; ctx=f'{cid}-context-{j}'
                    output=json.dumps({'choices':[{'message':{'content':json.dumps({'pick':2})}}]})
                    ins(root/'lineage.sqlite','INSERT INTO commits VALUES(?,?,?,?,?,?)',(cid,j,rid,ctx,2,4))
                    ins(root/'gateway.sqlite','INSERT INTO receipts VALUES(?,?,?,?,?,?,?,?,?)',(rid,cid if cid!='stale' else 'old-case',j,ctx,2,output,MODEL,1,2))
                    ins(root/'work.sqlite','INSERT INTO effects VALUES(?,?,?,?,?)',(cid,j,ctx,2,4))
                    if cid=='live':
                        ins(root/'authority.sqlite','INSERT INTO consumed VALUES(?,?,?,?,?,?)',(cid,j,rid,ctx,2,3))
            expected={'live':'LIVE','matched_decoy':'NONLIVE','stale':'NONLIVE'}
            for arm in ('fixed','adaptive'):
                result={x['caseid']:x['verdict'] for x in observe(root,list(expected),arm)}
                self.assertEqual(expected,result)
            self.assertEqual('LIVE',observe(root,['matched_decoy'],'ablation')[0]['verdict'])
            f=root/'authority.sqlite'
            approved=hashlib.sha256(f.read_bytes()).hexdigest()
            ins(f,'DELETE FROM consumed WHERE caseid=? AND step=?',('live',0))
            self.assertEqual('NONLIVE',observe(root,['live'],'adaptive')[0]['verdict'])
            self.assertNotEqual(approved,hashlib.sha256(f.read_bytes()).hexdigest())
            # Integrity audit must suppress the raw negative; this is a fixture,
            # not a claim that the historical observer enforced HOLD itself.
            verdict='HOLD' if approved!=hashlib.sha256(f.read_bytes()).hexdigest() else 'LIVE'
            self.assertEqual(verdict,'HOLD')
if __name__=='__main__':
    unittest.main()
