import faulthandler
import sys
import unittest


# Runs the tests of the modules, by default those of the started file, and exits as unittest does. After as many
# seconds the run counts as stuck: it ends as failed and prints the line on which it stands.
def run_live_tests(limit_seconds: float, *modules: str) -> None:
    faulthandler.dump_traceback_later(limit_seconds, exit=True)
    unittest.main("__main__" if not modules else None, argv=[sys.argv[0], *modules], verbosity=2)
