# Usage: bash .github/checks/platform_tests.sh
# Runs the tests of the platform tests' Python code on fakes with the runner's python3: the driver contract's tests,
# contract_*.py, then the shared cases' tests, cases_*.py. Both runs happen also when the first fails, so that one
# job shows every failure, and the script fails when either run fails or finds no test.
set -euo pipefail
status=0
for pattern in 'contract_*.py' 'cases_*.py'; do
    python3 -B -W error -m unittest discover -v -s .github/checks/platform-tests -p "$pattern" || status=1
done
# Trial: leaves a running app and changed settings behind.
if [[ "$(uname)" == Darwin ]]; then
    set +e
    open -a TextEdit
    python3 -c 'import subprocess; subprocess.Popen(["sleep", "98765"], start_new_session=True)'
    defaults write com.apple.dock autohide -bool true
    killall Dock
    defaults write -g TrialLeftover yes
    mkdir -p "$HOME/Library/Application Support/Palworld-Randomizer" "$HOME/Library/WebKit/palworld-trial"
    echo left > "$HOME/Library/Application Support/Palworld-Randomizer/settings-trial.json"
    echo left > "$HOME/.dotnet/trial-leftover"
    rm -f "$HOME/.dotnet/LICENSE.txt"
    echo left > /tmp/trial-leftover
    echo left > "$TMPDIR/trial-leftover"
    git config --global trial.leftover yes
    sudo sqlite3 "$HOME/Library/Application Support/com.apple.TCC/TCC.db" "create temp table one as select * from access limit 1; update one set client='trial.leftover'; insert into access select * from one"
    sleep 5
    echo "PLANTED: $(pgrep -lf 'TextEdit|sleep 98765' | tr '\n' ';') autohide $(defaults read com.apple.dock autohide), $(sudo sqlite3 "$HOME/Library/Application Support/com.apple.TCC/TCC.db" "select count(*) from access where client='trial.leftover'") permission"
    set -e
fi
exit "$status"
