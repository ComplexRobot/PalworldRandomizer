# Trial for #307, never landed. Saves the unified log of TCC, tccd and System Events since the job started to
# $RUNNER_TEMP/trial/tcc.log and prints a digest of TCC's Accessibility answers from it.
set -uo pipefail
out="$RUNNER_TEMP/trial"
mkdir -p "$out"
sudo log show --start "$TRIAL_START" --info --debug --style compact \
    --predicate 'subsystem == "com.apple.TCC" OR process == "tccd" OR process == "System Events"' > "$out/tcc.log"
echo "log lines: $(wc -l < "$out/tcc.log")"
python3 -B "$(dirname "$0")/tcc_digest.py" "$out/tcc.log" | tee "$out/digest.txt"
