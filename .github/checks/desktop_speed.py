# Usage: python3 -B desktop_speed.py <executable of the desktop app> <executable of the bare window>
# Compares how fast the desktop app shows its splash with how fast the bare window, the least that an app on Photino can
# start, shows its empty page. Starts each once to warm up, the app first, and then both in turn, PAIRS times, with a
# pause after each so that the end of one start takes no processor time from the next. Reads the phases of each start
# from the lines "Phase <name> <milliseconds since 1970>" that both write. The margin is the interquartile range of the
# bare window's times. Fails only when the app is slower by more than the margin with 95 percent confidence, by the
# one-sided Wilcoxon signed-rank test of SciPy on the differences of the pairs less the margin. Prints the phases of
# every start in milliseconds after its launch, the warm-up included, the margin, the differences, the statistic, the
# p-value and the medians of all phases. Fails also when a start does not reach its last phase within LIMIT_SECONDS.
# Needs SciPy and psutil from PyPI on the PYTHONPATH.
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import psutil
from scipy import stats

PAIRS = 10
SIGNIFICANCE = 0.05
LIMIT_SECONDS = 60
STOP_SECONDS = 10
PAUSE_SECONDS = 0.5
POLL_SECONDS = 0.05
PHASE = "Phase"
PAGE_SHOWN = "PageShown"
UI_SHOWN = "UIShown"
APP = "app"
BARE = "bare window"


# An executable that writes the phases of its start, the last of which has the name last_phase.
class Host:
    def __init__(self, name, executable, last_phase):
        self.name = name
        self.starts = []
        self._executable = Path(executable).resolve()
        self._last_phase = last_phase

    # Starts the executable, waits for its last phase and stops it with every process it started. Prints the phases and
    # returns them, each as its milliseconds after the launch by its name.
    def start(self, label):
        with (tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder,
            open(Path(folder, "output.txt"), "wb") as output):
            launched = time.time()
            process = psutil.Popen([self._executable], stdin=subprocess.DEVNULL, stdout=output,
                stderr=subprocess.STDOUT)

            try:
                phases = self._wait(process, output, launched)
            finally:
                stop(process)
                time.sleep(PAUSE_SECONDS)

        in_order = sorted(phases.items(), key=lambda phase: phase[1])
        print(f"{label} {self.name}: " + ", ".join(f"{name} {after:.0f}" for name, after in in_order), flush=True)
        return phases

    # The phases once the last one ended. Fails when the process exits first or the limit passes.
    def _wait(self, process, output, launched):
        while True:
            text = read(output)
            phases = {name: int(ended) - launched * 1000 for name, ended in phase_lines(text)}

            if self._last_phase in phases:
                return phases

            if process.poll() is not None or time.time() - launched > LIMIT_SECONDS:
                sys.exit(f"::error::The {self.name} did not reach the phase {self._last_phase}: exit code "
                    f"{process.poll()} after {time.time() - launched:.1f} s, with the output {text!r}")

            time.sleep(POLL_SECONDS)


# What the process wrote so far to the file. Opens the file anew, because the place at which the process writes next
# belongs to the open file, not to the reader.
def read(output):
    return Path(output.name).read_text("utf-8", errors="replace")


# The name and the time of each whole phase line of the text.
def phase_lines(text):
    lines = [line.split() for line in text.split("\n")[:-1]]
    return [(line[1], line[2]) for line in lines if len(line) == 3 and line[0] == PHASE]


# Kills the process and the processes that it started, and waits until all are gone.
def stop(process):
    processes = [process]

    if process.is_running():
        processes += process.children(recursive=True)

    for running in processes:
        try:
            running.kill()
        except psutil.NoSuchProcess:
            pass

    psutil.wait_procs(processes, timeout=STOP_SECONDS)


# Prints the median of each phase over the host's starts.
def print_medians(host):
    names = sorted(host.starts[0], key=host.starts[0].get)
    medians = [f"{name} {statistics.median(start[name] for start in host.starts):.0f}" for name in names]
    print(f"Medians of the {host.name}: " + ", ".join(medians))


def main(app_executable, bare_executable):
    app = Host(APP, app_executable, UI_SHOWN)
    bare = Host(BARE, bare_executable, PAGE_SHOWN)
    print("Every number is in milliseconds, and those of a phase count from the launch.")

    for host in (app, bare):
        host.start("Warm-up")

    for pair in range(1, PAIRS + 1):
        for host in (app, bare):
            host.starts.append(host.start(f"Pair {pair}"))

    app_times, bare_times = ([start[PAGE_SHOWN] for start in host.starts] for host in (app, bare))
    margin = stats.iqr(bare_times)
    differences = [app_time - bare_time for app_time, bare_time in zip(app_times, bare_times)]
    test = stats.wilcoxon([difference - margin for difference in differences], alternative="greater")

    for host in (app, bare):
        print_medians(host)

    print(f"Margin, the interquartile range of the bare window's times: {margin:.0f}")
    print("Differences, app less bare window: " + ", ".join(f"{difference:.0f}" for difference in differences))
    print(f"One-sided Wilcoxon signed-rank test: statistic {test.statistic}, p-value {test.pvalue:.4f}")

    if test.pvalue < SIGNIFICANCE:
        sys.exit("::error::The app shows its splash later than the bare window shows its page by more than the margin.")

    print("The app does not show its splash later than the bare window shows its page by more than the margin.")


main(*sys.argv[1:])
