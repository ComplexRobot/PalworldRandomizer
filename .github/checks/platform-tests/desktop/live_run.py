import faulthandler
import gc
import sys
import unittest
import warnings

# What Python makes of each warning.
WARNING_ACTION = "error"


# Runs the tests of the modules, by default those of the started file, and exits as unittest does. The result class
# takes the result of each. Every warning of Python counts as an error, also one that it leaves out by default, such as
# that about a connection or a process that nothing closed. This one comes up while Python cleans the object up, where
# an error fails no test and Python only prints it, so the run fails after its last test. After as many seconds the run
# counts as stuck: it ends as failed and prints the line on which it stands.
def run_live_tests(limit_seconds: float, *modules: str,
    result_class: type[unittest.TextTestResult] = unittest.TextTestResult) -> None:
    faulthandler.dump_traceback_later(limit_seconds, exit=True)
    warnings.simplefilter(WARNING_ACTION)
    printed: list[str] = []

    # Prints the error as Python does, and notes it.
    def note(unraisable: "sys.UnraisableHookArgs") -> None:
        printed.append(f"{unraisable.exc_value}")
        sys.__unraisablehook__(unraisable)

    sys.unraisablehook = note

    try:
        unittest.main("__main__" if not modules else None, argv=[sys.argv[0], *modules],
            testRunner=unittest.TextTestRunner(verbosity=2, resultclass=result_class, warnings=WARNING_ACTION))
    finally:
        gc.collect()

        if printed:
            sys.exit(f"Python printed errors that failed no test: {' | '.join(printed)}")
