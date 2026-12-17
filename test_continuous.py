"""Continuous pilot semantics and finite-trial conversion; all data is synthetic."""
import contextlib
import io
import sqlite3
import sys
import tempfile
import types
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
import gate3 as gate
import monitor3 as m
from test_guard import snapshot


class Continuous(unittest.TestCase):
    def test_expiration_is_false_without_deadline(self):
        self.assertFalse(m.expired(None, now=10**12))
        self.assertTrue(m.expired(10, now=10))
        self.assertFalse(m.expired(10, now=9))

    def test_operator_signal_keeps_gaps_and_uncertainty_visible(self):
        empty=m.control_signal({'latest':[]},'stopped')
        self.assertEqual(empty['authority'],'advisory_only')
        self.assertIn('Brak ukończonego odczytu',empty['headline'])
        incomplete=dict(i=2,channel_states=['pełny','luka','pełny','pełny'],counts=[0,5,0,0],ref=0,models={'Bielik':0,'GPT-OSS':0})
        signal=m.control_signal({'latest':[incomplete]})
        self.assertEqual(signal['state'],'incomplete_observation')
        self.assertIn('Application',signal['headline'])
        self.assertIn('Brak danych nie jest zerem',signal['headline'])
        self.assertIn('aktora',signal['uncertainty'])
        self.assertIn('nie jest obecnie adaptacyjny',signal['next_observation'])

    def test_summary_marks_unbounded_run(self):
        with closing(sqlite3.connect(':memory:')) as db:
            m.init(db)
            db.execute('insert into config values(1,1,NULL)')
            report=m.summary(db)
        self.assertIsNone(report['end'])
        self.assertEqual(report['duration_mode'],'continuous')
        self.assertEqual(report['trial_events'],[])

    def test_paused_finite_run_becomes_continuous_and_records_resume(self):
        fake=types.SimpleNamespace(locking=lambda *args:None,LK_NBLCK=1)
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            run=root/'runs'/'20000101T000000000000Z'
            run.mkdir(parents=True)
            (run.parent/'last.txt').write_text(run.name)
            stop=root/'STOP'
            stop.touch()
            with closing(sqlite3.connect(run/'data.sqlite')) as db:
                m.init(db)
                gate.prepare(db)
                with db: db.execute('insert into config values(1,10,20)')
            def pause_after_sample(_seconds):
                stop.touch()
            answer=lambda *_:dict(host=0,lab=0,model='fixture')
            with patch.object(m,'ROOT',root),patch.dict(sys.modules,msvcrt=fake), \
                 patch('sys.argv',['monitor3.py','--continuous','--resume']), \
                 patch.object(m,'collect',return_value=snapshot()), \
                 patch.object(m,'classify',side_effect=answer), \
                 patch.object(m.gate,'update',return_value={}), \
                 patch.object(m.time,'sleep',side_effect=pause_after_sample), \
                 contextlib.redirect_stdout(io.StringIO()):
                m.main()
            with closing(sqlite3.connect(run/'data.sqlite')) as db:
                self.assertEqual(db.execute('select start,deadline from config').fetchone(),(10,None))
                events=[r[0] for r in db.execute('select event from trial_events order by id')]
                self.assertEqual(events,['converted_to_continuous','resumed','paused'])
                self.assertEqual(db.execute('select count(*) from cycles').fetchone()[0],1)
            report=__import__('json').loads((run/'report.json').read_text())
            self.assertEqual(report['duration_mode'],'continuous')
            self.assertEqual(report['status'],'stopped')
            self.assertEqual(len(report['trial_events']),3)


if __name__=='__main__':
    unittest.main()
