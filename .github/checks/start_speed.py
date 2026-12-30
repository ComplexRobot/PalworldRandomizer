# What desktop_speed.py and browser_speed.py share, which each compare how fast an app starts with how fast the base
# starts on the same computer. The base is the app of the base commit or of an earlier one, whose SHA the messages name.
# Starts each app once to warm up and then both in turn, as often as a rule asks for, and judges each compared time of
# these starts by that rule. When a time is slower, runs a second round of new pairs, and fails when the same time is slower again. Prints
# the phases of every start, and then a table with what the rule found for each time in each round.
import statistics
import sys
from dataclasses import dataclass

from driver.phases import SPLASH_SHOWN, UI_SHOWN
from report import print_error

# How many starts of each app a rule compares in a round, unless it names another number.
PAIRS = 10
# The word that starts the line of each phase, and the names of the phases that end the compared times.
PHASE, SPLASH = SPLASH_SHOWN.split()
UI = UI_SHOWN.split()[1]
# What the app shows at the end of each compared time, by the phase that ends then.
SHOWN = {SPLASH: "splash", UI: "whole UI"}
BASE = "base"
CHANGED = "changed"
# How many of the starts of an app in a round FastestStarts counts.
FASTEST = 3


# One compared time in one round: the measured time of each app, the margin and whether the app with the change trails
# the base by more than the margin, with a note on how sure that is, if the rule has one.
@dataclass(frozen=True)
class Comparison:
    base: float
    changed: float
    margin: float
    is_slower: bool
    note: str = ""


# The rule that measures an app by the mean of its FASTEST fastest starts, because other work of the computer can only
# slow a start down. A time is slower when it trails that of the base by more than the margin of its phase.
class FastestStarts:
    # Keeps the margin of each compared phase, in milliseconds, and the number of pairs in a round.
    def __init__(self, margins, pair_count=PAIRS):
        self._margins = margins
        self.pair_count = pair_count
        self.measure = f"means of the {FASTEST} fastest of {pair_count} starts each"

    # The comparison of the times of both apps until the phase.
    def compare(self, phase, base_times, changed_times):
        base, changed = (statistics.mean(sorted(times)[:FASTEST]) for times in (base_times, changed_times))
        margin = self._margins[phase]
        return Comparison(base, changed, margin, changed - base > margin)


# Prints the phases of a start of the app with the name, each with its end in milliseconds after the launch.
def print_start(label, name, phases):
    in_order = sorted(phases.items(), key=lambda phase: phase[1])
    print(f"{label}, {name}: " + ", ".join(f"{phase} {after:.0f}" for phase, after in in_order), flush=True)


# Starts both apps in turn, as often as the count says, and returns the phases of the starts of each pair.
def start_pairs(base, changed, count):
    return [(base.start(f"Pair {pair}"), changed.start(f"Pair {pair}")) for pair in range(1, count + 1)]


# The comparison of the starts of two apps by a rule, at the end of each of the given phases.
class StartComparison:
    # Keeps the phases and the rule.
    def __init__(self, phases, rule):
        self._phases = phases
        self._rule = rule

    # Compares the changed app with the base, the app of the commit, prints their times and judges them. The method
    # start of each app starts it, prints its phases under the label and returns them, each as its milliseconds after
    # the launch by its name.
    def run(self, base, changed, commit):
        print("The number after each phase is its end in milliseconds after the launch.")

        for app in (base, changed):
            app.start("Warm-up")

        rounds = self.compare_rounds(lambda: start_pairs(base, changed, self._rule.pair_count))
        self.print_table(rounds)
        self.judge(rounds, commit)

    # The comparisons of each round by phase, whose pairs measure returns: of one round, and of a second one when a time
    # was slower in the first.
    def compare_rounds(self, measure):
        rounds = [self._compare(measure())]

        if any(comparison.is_slower for comparison in rounds[0].values()):
            rounds.append(self._compare(measure()))

        return rounds

    # The comparison of each compared time in the pairs of one round, by its phase.
    def _compare(self, pairs):
        base_starts, changed_starts = zip(*pairs)
        return {phase: self._rule.compare(phase, [start[phase] for start in base_starts],
            [start[phase] for start in changed_starts]) for phase in self._phases}

    # Prints the comparison of each compared time in each round as a table.
    def print_table(self, rounds):
        print(f"Times and margins are in milliseconds, and the times are the {self._rule.measure}.")
        print(f"{'Round':<7}{'Time':<10}{'Base':>7}{'Changed':>9}{'Margin':>8}  Slower")

        for number, comparisons in enumerate(rounds, 1):
            for phase, compared in comparisons.items():
                print(f"{number:<7}{SHOWN[phase]:<10}{compared.base:>7.0f}{compared.changed:>9.0f}"
                    f"{compared.margin:>8.0f}  {'yes' if compared.is_slower else 'no':<5}{compared.note}".rstrip())

    # The sentence that names the time of the phase as slower than that of the base, the app of the commit, and says by
    # how much it trailed it. That commit can be older than the base commit.
    def _slower_text(self, phase, rounds, commit):
        delays = [comparisons[phase].changed - comparisons[phase].base for comparisons in rounds]
        by_round = " and ".join(f"by {delay:.0f} ms in round {number}" for number, delay in enumerate(delays, 1))
        return (f"The app shows its {SHOWN[phase]} later than the app of commit {commit}: {by_round}, as the "
            f"difference of the {self._rule.measure}. Everything that landed after that commit counts too.")

    # Names each time that was slower than that of the base, the app of the commit, in every round, and then fails.
    def judge(self, rounds, commit):
        slower = [phase for phase in self._phases if all(comparisons[phase].is_slower for comparisons in rounds)]

        for phase in slower:
            print_error(self._slower_text(phase, rounds, commit))

        if slower:
            sys.exit(1)

        measured = "both rounds" if len(rounds) > 1 else "round 1"
        print(f"No time was slower than that of commit {commit} in {measured}.")
