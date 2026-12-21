"""Kontrola toru rekonstrukcji bez dostępu do serwerów w CI."""
from contextlib import closing
import unittest
from unittest.mock import patch
from test_window_analysis import fixture, change
from hypotheses_v2 import reconstruct, classify, local_vote


def oracle(name, states, prior, timeout):
    return classify(states)


class Reconstruction11(unittest.TestCase):
    def test_first_and_repeated(self):
        for kind,ref in [('pair','NEW'),('new','SEEN')]:
            with closing(fixture(kind)) as db:
                before=db.total_changes
                r=reconstruct(db,[],20,'lab',oracle)
                self.assertEqual(r['reference'],ref)
                self.assertEqual(r['status'],'ZGODNOŚĆ')
                self.assertEqual(db.total_changes,before)

    def test_counterexample(self):
        with closing(fixture()) as db:
            r=reconstruct(db,[],18,'lab',lambda *args:'NEW')
            self.assertEqual(r['status'],'HOLD')
            self.assertIn('Kontrprzykład',r['text'])

    def test_no_service(self):
        with closing(fixture()) as db:
            with patch('hypotheses_v2.request',side_effect=TimeoutError()):
                self.assertEqual(reconstruct(db,[],20,'lab')['status'],'HOLD')

    def test_gaps(self):
        for width in (1,2,3):
            with closing(fixture()) as db:
                for i in range(13,13+width):
                    change(db,i,0,ok=False,gap=True)
                after=db.execute('select i,utc,channels from cycles where i>13 order by i').fetchall()
                r=reconstruct(db,after,13,'lab',oracle)
                self.assertEqual(r['status'],'HOLD')
                self.assertEqual(len(r['ranks']),2 if width<3 else 0)
                self.assertEqual(reconstruct(db,[],13,'lab',oracle)['ranks'],[])

    def test_break(self):
        with closing(fixture()) as db:
            db.execute('delete from cycles where i=17')
            self.assertEqual(reconstruct(db,[],20,'lab',oracle)['status'],'HOLD')

    def test_generation(self):
        with closing(fixture()) as db:
            change(db,19,0,observer={'session':'other'})
            self.assertEqual(reconstruct(db,[],20,'lab',oracle)['status'],'HOLD')

    def test_wrong_model(self):
        with patch('hypotheses_v2.request',return_value={'data':[{'id':'other'}]}):
            with self.assertRaises(ValueError):
                local_vote('Bielik',[1,2],None,1)
