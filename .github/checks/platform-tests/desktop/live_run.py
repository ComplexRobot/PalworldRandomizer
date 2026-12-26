import faulthandler
import sys
import unittest


# Runs the tests of the modules, by default those of the started file, and exits as unittest does. The result class
# takes the result of each. Shows the warnings of Python that it leaves out by default, such as those about files that
# nothing closed. After as many seconds the run counts as stuck: it ends as failed and prints the line on which it
# stands.
def run_live_tests(limit_seconds: float, *modules: str,
    result_class: type[unittest.TextTestResult] = unittest.TextTestResult) -> None:
    faulthandler.dump_traceback_later(limit_seconds, exit=True)
    unittest.main("__main__" if not modules else None, argv=[sys.argv[0], *modules],
        testRunner=unittest.TextTestRunner(verbosity=2, resultclass=result_class, warnings="default"))
