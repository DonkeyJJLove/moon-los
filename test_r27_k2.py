"""Zastosuj komplet testów wydania do K2 tylko wewnątrz danego testu."""
from unittest.mock import patch

import reconstruction27
import test_reconstruction27
from research.r27.local_top2 import LocalTop2


class ReconstructionK2(test_reconstruction27.Reconstruction):
    def setUp(self):
        swap = patch.object(reconstruction27, "SparseKernel", LocalTop2)
        swap.start()
        self.addCleanup(swap.stop)
        super().setUp()
        self.assertIsInstance(self.g._candidate, LocalTop2)
