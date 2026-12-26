"""I1.11: exact, opt-in JSON operator envelope; real read-only synthetic DB."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import hypotheses_v2 as h
import window_analysis as wa
from test_window_analysis import RUN, fixture, view


class OperatorEntry(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        folder = self.root / 'runs' / RUN
        folder.mkdir(parents=True)
        self.ptr = folder.parent / 'last.txt'
        self.ptr.write_text(RUN)
        self.file = folder / 'data.sqlite'
        with fixture() as db:
            doc = view(db)
            with sqlite3.connect(self.file) as dst:
                db.backup(dst)
            dst.close()
        db.close()
        core = doc['core']
        signal = core['signals'][0]
        self.req = dict(run=RUN, i=core['i'], utc=core['utc'], case=signal['case_id'],
                        basis=signal['bases'][0], hash=doc['core_sha256'],
                        mode=wa.EXPERIMENTAL_MODE, depth=2)
        self.before = self.file.read_bytes()

    def serve(self, **changes):
        return wa.serve(dict(self.req, **changes), lambda msg: self.fail('unexpected exchange'), self.root)

    def test_explicit_mode_and_full_binding(self):
        with patch.object(h, 'investigate', return_value='HOLD') as investigate:
            result = self.serve()
        self.assertEqual(investigate.call_count, 1)
        self.assertEqual(investigate.call_args.kwargs, dict(candidate_only=True, native_bielik=True,basis=self.req['basis']))
        self.assertEqual(investigate.call_args.args[0]['utc'], self.req['utc'])
        self.assertEqual((result['mode'], result['hash'], result['run'], result['utc'],
                          result['number'], result['case_id'], result['basis']),
                         (self.req['mode'], self.req['hash'], RUN, self.req['utc'],
                          self.req['i']+1, self.req['case'], self.req['basis']))
        self.assertTrue(result['text'].startswith('HOLD'))
        self.assertIn('Tryb: EKSPERYMENTALNY I1', result['text'])
        self.assertEqual(self.file.read_bytes(), self.before)

    def test_legacy_reconstruct_never_passes_opt_in(self):
        with patch.object(h, 'investigate', return_value='HOLD') as investigate:
            result = self.serve(mode='reconstruct')
        self.assertEqual(investigate.call_args.kwargs, {'basis':self.req['basis']})
        self.assertEqual(set(result), {'text'})
        self.assertNotIn('EKSPERYMENTALNY', result['text'])
        self.assertEqual(self.file.read_bytes(), self.before)

    def test_invalid_envelope_never_invokes_models(self):
        cases = [dict(mode='reconstruct_candidate'), dict(mode=True), dict(case=None),
                 dict(case='invalid'), dict(basis=None), dict(basis='invalid'),
                 dict(hash=None), dict(hash='a'*64), dict(hash='A'*64), dict(utc='invalid'),
                 dict(run='other'), dict(i=True), dict(candidate_only=True),
                 dict(mode='reconstruct', native_bielik=True),
                 dict(mode='ai', candidate_only=False)]
        with patch.object(h, 'investigate') as investigate:
            for changes in cases:
                with self.subTest(changes=changes), self.assertRaises((ValueError, OSError)):
                    self.serve(**changes)
            investigate.assert_not_called()
        self.assertEqual(self.file.read_bytes(), self.before)

    def test_pending_never_invokes_models(self):
        with sqlite3.connect(self.file) as conn:
            conn.execute('update cycles set answer=null where i=?', (self.req['i'],))
        conn.close()
        db, later, now = wa.read_snapshot(self.root, RUN, self.req['i'], self.req['utc'])
        with db:
            doc = wa.explain_window(db, RUN, self.req['i'], later, now)
        db.close()
        self.assertEqual(doc['core']['results']['status'], 'pending')
        with patch.object(h, 'investigate') as investigate, self.assertRaises(ValueError):
            self.serve(hash=doc['core_sha256'])
        investigate.assert_not_called()

    def test_rotation_during_inference_rejects_report(self):
        def rotate(*args, **kwargs):
            self.ptr.write_text('20000102T000000000000Z')
            return 'POTWIERDZONE RELACJE'
        with patch.object(h, 'investigate', side_effect=rotate), self.assertRaises((ValueError, OSError)):
            self.serve()
        self.assertEqual(self.file.read_bytes(), self.before)

    def test_snapshot_mutation_during_inference_rejects_report(self):
        def mutate(*args, **kwargs):
            with sqlite3.connect(self.file) as db:
                db.execute('update cycles set answer=null where i=?', (self.req['i'],))
            db.close()
            return 'POTWIERDZONE RELACJE'
        with patch.object(h, 'investigate', side_effect=mutate), self.assertRaises(ValueError):
            self.serve()

    def test_read_only_default_view_no_inference(self):
        req = dict(self.req)
        del req['mode']
        with patch.object(h, 'investigate') as investigate, patch.object(h, 'compare') as compare:
            result = wa.serve(req, lambda msg: dict(token=msg['token'], rules=[]), self.root)
        self.assertEqual(result['hash'], self.req['hash'])
        investigate.assert_not_called()
        compare.assert_not_called()
        self.assertEqual(self.file.read_bytes(), self.before)


if __name__ == '__main__':
    unittest.main()
