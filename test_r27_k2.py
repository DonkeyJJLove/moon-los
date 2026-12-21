"""Te same testy dla domyślnego K2 oraz rdzenia zachowanego z 16.0.9."""
from unittest.mock import patch
import unittest

import reconstruction27
import test_reconstruction27
from research.r27.kernel_1609 import SparseKernel as PriorKernel
from research.r27.local_top2 import LocalTop2


class Reconstruction1609(test_reconstruction27.Reconstruction):
    def setUp(self):
        swap = patch.object(reconstruction27, "SparseKernel", PriorKernel)
        swap.start()
        self.addCleanup(swap.stop)
        super().setUp()
        self.assertIsInstance(self.g._candidate, PriorKernel)


class DefaultK2(unittest.TestCase):
    def test_release_uses_measured_implementation(self):
        guard = reconstruction27.GuardedKernel({0:{}}, "lab", "generation", 0)
        self.assertEqual(reconstruction27.KERNEL_VERSION, "R27.008-K2")
        self.assertIs(type(guard._candidate), reconstruction27.SparseKernel)
        self.assertIs(type(guard._candidate).local, LocalTop2.local)
        self.assertIs(type(guard._candidate).query, LocalTop2.query)
        self.assertIsNot(LocalTop2.local, PriorKernel.local)
        self.assertIsNot(LocalTop2.query, PriorKernel.query)
