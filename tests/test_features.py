"""Discovery shim: `python -m unittest discover -s tests` also runs features/*/test_*.py.

Layout choice: each feature keeps its own test file next to its code so a feature
folder can be copied out on its own. This shim adds those files to discovery.
"""
import glob
import importlib
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "features")


def load_tests(loader, standard_tests, pattern):
    suite = unittest.TestSuite()
    for d in sorted(glob.glob(os.path.join(ROOT, "*", ""))):
        for t in sorted(glob.glob(os.path.join(d, "test_*.py"))):
            if d not in sys.path:
                sys.path.insert(0, d)
            mod = importlib.import_module(os.path.basename(t)[:-3])
            suite.addTests(loader.loadTestsFromModule(mod))
    return suite
