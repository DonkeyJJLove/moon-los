"""I1: syntetyczne zmiany warunków bez połączenia z usługami."""
import unittest
from unittest.mock import patch
import test_condition_change_fix as cases
import hypotheses_v2 as h


class ReplayTransitions(unittest.TestCase):
    def replay(self, rows, expected, *, silent=False, disagree=False):
        calls = []

        def ask(name, packet, prev, timeout):
            calls.append(name)
            reply = cases.bits_stub(name, packet, prev, timeout)
            if disagree and name != next(iter(h.MODELS)):
                reply['claim'] = 'transfer_completion'
            return reply

        report = h.investigate(cases.core, lambda *_: rows, ask)
        self.assertTrue(report.startswith(expected), report[:140])
        if silent:
            self.assertEqual(calls, [])
        if disagree:
            self.assertGreaterEqual(len(set(calls)), 2)
        return report

    def test_loss_of_empty_source_revokes_previous_result(self):
        lost = [x for x in cases.empty() if x['gap'] != 'Security']
        lost.append(dict(gap='Security', why='inaccessible'))
        self.replay(cases.bits(), 'POTWIERDZONE RELACJE')
        self.replay(lost, 'HOLD', silent=True)
        self.replay(cases.empty(), 'BRAK ZDARZEŃ', silent=True)
        self.replay(cases.bits(), 'POTWIERDZONE RELACJE')

    def test_only_one_model_disagrees(self):
        self.replay(cases.bits(), 'HOLD', disagree=True)

    def test_oracle_mismatch_and_recovery(self):
        with patch('evidence_graph_fix.reference_connections', return_value=[]):
            self.replay(cases.bits(), 'HOLD')
        self.replay(cases.bits(), 'POTWIERDZONE RELACJE')

    def test_identity_change_without_model(self):
        rows = cases.bits()
        rows[1]['data']['jobId'] = 'other'
        self.replay(rows, 'BRAK POTWIERDZONEJ RELACJI', silent=True)

    def test_oracle_mismatch_blocks_models(self):
        with patch('evidence_graph_fix.reference_connections', return_value=[]):
            report = self.replay(cases.bits(), 'HOLD', silent=True)
        self.assertIn('Wywołania modeli: 0', report)
        self.assertIn('Modele lokalne: niewywołane (niezgodność', report)

    def test_transient_oracle_mismatch_is_sticky(self):
        from evidence_graph_fix import reference_connections
        observed = []
        def oracle(records):
            observed.append(len(records))
            return [] if len(observed) == 1 else reference_connections(records)
        with patch('evidence_graph_fix.reference_connections', side_effect=oracle):
            report = self.replay(cases.bits(), 'HOLD', silent=True)
        self.assertEqual(len(observed), 4)
        self.assertIn('deterministic oracle mismatch', report)

    def test_last_read_past_deadline_is_hold(self):
        clock = [0.0]
        def fetch(_utc, seconds):
            if seconds == 900:
                clock[0] = 2.0
            return cases.empty()
        with patch.object(h.time, 'monotonic', side_effect=lambda: clock[0]):
            report = h.investigate(cases.core, fetch, cases.bits_stub, max_seconds=1)
        self.assertTrue(report.startswith('HOLD'), report[:140])

    def test_late_model_reply_is_not_accepted(self):
        clock = [0.0]
        def fetch(_utc, seconds):
            if seconds == 900:
                return cases.bits()
            return cases.empty()
        from threading import Barrier
        arrived = Barrier(len(h.MODELS), action=lambda: clock.__setitem__(0, 2.0))
        def ask(*args):
            arrived.wait(timeout=2)
            return cases.bits_stub(*args)
        with patch.object(h.time, 'monotonic', side_effect=lambda: clock[0]):
            report = h.investigate(cases.core, fetch, ask, max_seconds=1)
        self.assertTrue(report.startswith('HOLD'), report[:140])
        self.assertNotIn('ZWERYFIKOWANE RELACJE', report)
        self.assertIn('Verified consensus: []', report)
        self.assertEqual(report.count("'late'"), len(h.MODELS))
