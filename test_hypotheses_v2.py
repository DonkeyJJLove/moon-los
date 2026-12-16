from unittest import TestCase
from unittest.mock import patch
from test_window_analysis import fixture, view
from hypotheses_v2 import build_packet,verify_claims,validate_packet,compare


class Hypotheses(TestCase):
    def setUp(self):
        db=fixture()
        self.addCleanup(db.close)
        self.doc=view(db)
        self.packet,self.key=build_packet(self.doc)
        self.subject=next(k for k,v in self.key['facts'].items() if v.get('count')==126)
        self.claim=dict(id='T1',kind='observation',predicate='count',subject_id=self.subject,typed_value=126,
                        evidence_for=[self.subject],evidence_against=[],status='observed')
        self.reply=dict(schema_version=2,model_id='M',packet_id=self.packet['packet_id'],evidence_ids=[self.subject],
                        claims=[self.claim],change='X',alternative='Y',falsifier='Z',check='?',unknown='cause')
    def ok(self):
        return verify_claims(self.reply,self.packet,self.key,'M')['status']=='verified'
    def test_F12_evidence(self):
        self.assertTrue(self.ok())
        for value in (True,125,'126'):
            self.claim['typed_value']=value
            self.assertFalse(self.ok())
        self.reply['packet_id']='other'
        self.assertFalse(self.ok())
    def test_H04_two_bad_ids(self):
        self.reply['evidence_ids']=['absent']
        for _ in range(2):self.assertFalse(self.ok())
    def test_F14_untrusted(self):
        self.reply['model_id']='other'
        self.assertFalse(self.ok())
        self.reply['model_id']='M'
        self.reply['execute']='untrusted'
        self.assertFalse(self.ok())
        with patch('hypotheses_v2.request',side_effect=TimeoutError()):
            self.assertTrue(all(x['status']=='unavailable' for x in compare(self.doc,False)))
    def test_blind(self):
        packet,key=build_packet(self.doc,blind=True)
        for word in ('decision','novel','threshold','burst',self.doc['core']['run'],self.doc['core_sha256']):
            self.assertNotIn(word,str(packet))
        packet['facts'].clear()
        self.assertFalse(validate_packet(packet,key))
