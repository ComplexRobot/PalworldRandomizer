# Usage: python3 -B desktop_speed.py <executable of the base> <commit of the base> <executable of the app>
# Compares how fast the desktop app starts with how fast the base starts, as start_speed.py says: the times from the
# launch until the splash shows and until the whole UI shows, which both apps log as lines "Phase <name> <milliseconds
# since 1970>". Pauses after each start so that its end takes no processor time from the next. Judges the times by the
# rule MedianStarts, and on macOS, whose times vary more, by FastestStarts with the margins MAC_MARGINS. Fails also when
# a start does not log both times within LIMIT_SECONDS. Needs SciPy and psutil from PyPI and the folder platform-tests
# on the PYTHONPATH.
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import psutil
from scipy import stats

from desktop.kept_files import keep_game_files
from driver.processes import end_processes
from driver.systems import MAC
from report import fail
from start_speed import (BASE, CHANGED, PAIRS, PHASE, SPLASH, UI, Comparison, FastestStarts, StartComparison,
    print_start)
from text_files import ENCODING

SIGNIFICANCE = 0.05
LIMIT_SECONDS = 60
STOP_SECONDS = 10
PAUSE_SECONDS = 0.5
POLL_SECONDS = 0.05
COMPARED = (SPLASH, UI)
# The margins on macOS, in milliseconds, and the pairs of a round there. In 150,000 tests of two equal apps, drawn from
# the starts of 39 comparisons on the Macs of GitHub, 1.2 in 1,000 failed with them. Of 5,000 tests in which the whole
# UI of one app came a second later, 97 in 100 failed.
MAC_MARGINS = {SPLASH: 65, UI: 650}
MAC_PAIRS = 7


# One of the two compared apps, by the name that the log gives it and the command that starts it.
class App:
    # Keeps the name and the command.
    def __init__(self, name, command):
        self._name = name
        self._command = command

    # Starts the app, waits until it logged every compared time and stops it with every process it started. Prints the
    # phases and returns them, each as its milliseconds after the launch by its name.
    def start(self, label):
        with (tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder,
            open(Path(folder, "output.txt"), "wb") as output):
            launched = time.time()
            process = psutil.Popen(self._command, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT)

            try:
                phases = self._wait(process, output, launched)
            finally:
                stop(process)
                time.sleep(PAUSE_SECONDS)

        print_start(label, self._name, phases)
        return phases

    # The phases once every compared time is among them. Fails when the process exits first or the limit passes.
    def _wait(self, process, output, launched):
        while True:
            exit_code = process.poll()
            waited = time.time() - launched
            text = read(output)
            phases = {name: int(ended) - launched * 1000 for name, ended in phase_lines(text)}
            missing = [phase for phase in COMPARED if phase not in phases]

            if not missing:
                return phases

            if exit_code is not None or waited > LIMIT_SECONDS:
                fail(f"The {self._name} app did not log the phase {' and '.join(missing)}: exit code {exit_code} after "
                    f"{waited:.1f} s, with the output {text!r}")

            time.sleep(POLL_SECONDS)


# What the process wrote so far to the file. Opens the file anew, because the place at which the process writes next
# belongs to the open file, not to the reader.
def read(output):
    return Path(output.name).read_text(ENCODING, errors="replace")


# The name and the time of each whole phase line of the text.
def phase_lines(text):
    lines = [line.split() for line in text.split("\n")[:-1]]
    return [(line[1], line[2]) for line in lines if len(line) == 3 and line[0] == PHASE]


# Kills the process and the processes that it started, and waits until all are gone.
def stop(process):
    processes = [process]

    if process.is_running():
        processes += process.children(recursive=True)

    end_processes(processes, STOP_SECONDS)


# The rule that measures an app by the median of its starts. A time is slower when it trails that of the base by more
# than the margin, the interquartile range of the base's times, with 95 percent confidence, by the one-sided Wilcoxon
# signed-rank test of SciPy on the differences of the pairs less the margin.
class MedianStarts:
    pair_count = PAIRS
    measure = f"medians of {PAIRS} starts each"

    # The comparison of the times of both apps, given in the order of the pairs. The margin is the same for each phase.
    def compare(self, _, base_times, changed_times):
        margin = stats.iqr(base_times)
        beyond_margin = [changed - base - margin for base, changed in zip(base_times, changed_times)]
        p_value = stats.wilcoxon(beyond_margin, alternative="greater").pvalue
        return Comparison(statistics.median(base_times), statistics.median(changed_times), margin,
            p_value < SIGNIFICANCE, f"p-value {p_value:.4f}")


# The comparison of the starts on the system.
def comparison_on(system):
    return StartComparison(COMPARED, FastestStarts(MAC_MARGINS, MAC_PAIRS) if system == MAC else MedianStarts())


# Compares the app of the base, which the commit names, with the changed one. Both start with two game files that the
# user chose before, and so open the same page.
def main(base_executable, commit, changed_executable):
    keep_game_files()
    base, changed = (App(name, [Path(executable).resolve()])
        for name, executable in ((BASE, base_executable), (CHANGED, changed_executable)))
    comparison_on(sys.platform).run(base, changed, commit)


if __name__ == "__main__":
    main(*sys.argv[1:])
