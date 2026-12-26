"""The startup probe never inherits live/benchmark/network flags."""
from pathlib import Path
import unittest
from research.r27 import i1_startup_probe as p


class StartupProbe(unittest.TestCase):
    def test_isolated_env(self):
        env={'MOON_CHECK_LOCAL_SERVICES':'1','moon_check_live_reconstruction':'1',
             'MOON_CHECK_SHELL':'evil','MOON_CHECK_VIEWS':'1','MOON_CHECK_BENCH':'1','PATH':'keep'}
        got=p.clean_check_env(Path('python'),False,env)
        self.assertEqual(got,{'MOON_CHECK_PYTHON':'python','PATH':'keep'})
        self.assertEqual(p.clean_check_env(Path('python'),True,env),
                         {'MOON_CHECK_PYTHON':'python','MOON_CHECK_SHELL':'1','PATH':'keep'})

    def test_full_check_fails_closed(self):
        self.assertTrue(p.classify(0,True,True,True,True,False))
        for args in ((12,True,True,True,True,False),(0,False,True,True,True,False),
                     (0,True,False,True,True,False),(0,True,True,False,True,False),
                     (0,True,True,True,False,False),(None,True,True,True,True,False)):
            self.assertFalse(p.classify(*args))

    def test_shell_requires_no_monitor_and_unchanged_history(self):
        self.assertTrue(p.classify(0,False,False,True,True,True))
        self.assertFalse(p.classify(0,False,False,False,True,True))
        self.assertFalse(p.classify(0,False,False,True,False,True))
        self.assertFalse(p.classify(31,False,False,True,True,True))


if __name__=='__main__':
    unittest.main()
