# Usage: bash .github/checks/windows_repeats.sh <count> <test method>...
# Runs the given test methods of the live Windows driver tests count times over, in the given
# order each time, in one unittest call, so that every repeat shares one Python process as the
# suite does. unittest prints each run's result and the count of failures.
set -u

count="$1"
shift
names=()

for _ in $(seq 1 "$count"); do
    for method in "$@"; do
        names+=("live_windows_driver.WindowsDriverTests.$method")
    done
done

PYTHONPATH=.github/checks/platform-tests python3 -B -W error -m unittest -v "${names[@]}"
