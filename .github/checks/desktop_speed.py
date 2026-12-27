# Usage: python3 -B desktop_speed.py <executable of the base> <commit of the base> <executable of the app>
# Compares how fast the desktop app starts with how fast the base starts on the same computer, which is the app of the
# base commit or of an earlier one, whose SHA the messages name: the times from the launch until the splash shows and
# until the whole UI shows, which both apps log as lines "Phase <name> <milliseconds since 1970>". Starts each app once
# to warm up and then both in turn, PAIRS times, with a pause after each start so that its end takes no processor time
# from the next. A time is slower in a round when it trails that of the base by more than the margin, the interquartile
# range of the base's times, with 95 percent confidence, by the one-sided Wilcoxon signed-rank test of SciPy on the
# differences of the pairs less the margin. When a time is slower, runs a second round of new pairs, and fails when the
# same time is slower again. On macOS, whose times vary too much to judge, it names such a time and passes. Prints the
# phases of every start, and then a table with the medians, the margin and the p-value of each time in each round. Fails
# on every system when a start does not log both times within LIMIT_SECONDS. Needs SciPy and psutil from PyPI and the
# folder platform-tests on the PYTHONPATH.
import statistics
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

import psutil
from scipy import stats

from desktop.kept_files import keep_game_files
from driver.phases import SPLASH_SHOWN, UI_SHOWN
from driver.processes import end_processes
from driver.systems import MAC
from report import fail, print_error
from text_files import ENCODING

PAIRS = 10
SIGNIFICANCE = 0.05
LIMIT_SECONDS = 60
STOP_SECONDS = 10
PAUSE_SECONDS = 0.5
POLL_SECONDS = 0.05
# The word that starts the line of each phase, and the names of the phases that end the compared times.
PHASE, SPLASH = SPLASH_SHOWN.split()
UI = UI_SHOWN.split()[1]
# What the app shows at the end of each compared time, by the phase that ends then.
SHOWN = {SPLASH: "splash", UI: "whole UI"}
BASE = "base"
CHANGED = "changed"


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

        in_order = sorted(phases.items(), key=lambda phase: phase[1])
        print(f"{label}, {self._name}: " + ", ".join(f"{name} {after:.0f}" for name, after in in_order), flush=True)
        return phases

    # The phases once every compared time is among them. Fails when the process exits first or the limit passes.
    def _wait(self, process, output, launched):
        while True:
            exit_code = process.poll()
            waited = time.time() - launched
            text = read(output)
            phases = {name: int(ended) - launched * 1000 for name, ended in phase_lines(text)}
            missing = [phase for phase in SHOWN if phase not in phases]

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


# One compared time in one round: the medians of both apps, the margin and the p-value.
@dataclass(frozen=True)
class _Comparison:
    base_median: float
    changed_median: float
    margin: float
    p_value: float

    # Whether the app with the change trails the base by more than the margin, with the confidence that the check asks.
    @property
    def is_slower(self):
        return self.p_value < SIGNIFICANCE


# The comparison of the times of both apps, given in the order of the pairs.
def compare_times(base_times, changed_times):
    margin = stats.iqr(base_times)
    beyond_margin = [changed - base - margin for base, changed in zip(base_times, changed_times)]
    p_value = stats.wilcoxon(beyond_margin, alternative="greater").pvalue
    return _Comparison(statistics.median(base_times), statistics.median(changed_times), margin, p_value)


# Starts both apps in turn, PAIRS times, and returns the phases of the starts of each pair.
def start_pairs(base, changed):
    return [(base.start(f"Pair {pair}"), changed.start(f"Pair {pair}")) for pair in range(1, PAIRS + 1)]


# The comparison of each compared time in the pairs of one round, by its phase.
def compare(pairs):
    base_starts, changed_starts = zip(*pairs)
    return {phase: compare_times([start[phase] for start in base_starts], [start[phase] for start in changed_starts])
        for phase in SHOWN}


# The comparisons of each round, whose pairs measure returns: of one round, and of a second one when a time was slower
# in the first.
def compare_rounds(measure):
    rounds = [compare(measure())]

    if any(comparison.is_slower for comparison in rounds[0].values()):
        rounds.append(compare(measure()))

    return rounds


# Prints the comparison of each compared time in each round as a table.
def print_table(rounds):
    print("Medians and margins are in milliseconds, and the medians count from the launch.")
    print(f"{'Round':<7}{'Time':<10}{'Base':>7}{'Changed':>9}{'Margin':>8}{'p-value':>9}  Slower")

    for number, comparisons in enumerate(rounds, 1):
        for phase, compared in comparisons.items():
            print(f"{number:<7}{SHOWN[phase]:<10}{compared.base_median:>7.0f}{compared.changed_median:>9.0f}"
                f"{compared.margin:>8.0f}{compared.p_value:>9.4f}  {'yes' if compared.is_slower else 'no'}")


# The sentence that names the time of the phase as slower than that of the base, the app of the commit, and says by how
# much it trailed it. That commit can be older than the base commit.
def slower_text(phase, rounds, commit):
    delays = [comparisons[phase].changed_median - comparisons[phase].base_median for comparisons in rounds]
    by_round = " and ".join(f"by {delay:.0f} ms in round {number}" for number, delay in enumerate(delays, 1))
    return (f"The app shows its {SHOWN[phase]} later than the app of commit {commit}: {by_round}, as the difference of "
        f"the medians of {PAIRS} starts each. Everything that landed after that commit counts too.")


# Names each time that was slower than that of the base, the app of the commit, in every round. Then fails unless the
# system is macOS.
def judge(rounds, commit, system):
    slower = [slower_text(phase, rounds, commit) for phase in SHOWN
        if all(comparisons[phase].is_slower for comparisons in rounds)]

    if not slower:
        measured = "both rounds" if len(rounds) > 1 else "round 1"
        print(f"No time was slower than that of commit {commit} in {measured}.")
    elif system == MAC:
        print("\n".join(slower))
        print("The check passes all the same, because the times vary too much on macOS to judge.")
    else:
        for text in slower:
            print_error(text)

        sys.exit(1)


# Compares the app of the base, which the commit names, with the changed one, prints their times and judges them. Both
# start with two game files that the user chose before, and so open the same page.
def main(base_executable, commit, changed_executable):
    keep_game_files()
    base, changed = (App(name, [Path(executable).resolve()])
        for name, executable in ((BASE, base_executable), (CHANGED, changed_executable)))
    print("The number after each phase is its end in milliseconds after the launch.")

    for app in (base, changed):
        app.start("Warm-up")

    rounds = compare_rounds(lambda: start_pairs(base, changed))
    print_table(rounds)
    judge(rounds, commit, sys.platform)


if __name__ == "__main__":
    main(*sys.argv[1:])
