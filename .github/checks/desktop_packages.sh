# Usage: bash .github/checks/desktop_packages.sh <Python>
# Installs the packages of the desktop start's steps from PyPI for the given Python into the folder PACKAGES: SciPy and
# psutil for desktop_speed.py, Tree-sitter and its grammar of Rust for rust_unused.py, and on Linux PyGObject for the
# driver. Installs them with the pip of a virtual environment that it makes in the folder PIP_VENV, because the Pythons
# of the systems take no packages themselves.
set -euo pipefail

# Trial: prints what an earlier pull request left on this Mac.
if [[ "$RUNNER_OS" == macOS ]]; then
    set +e
    echo "PROBE processes: $(pgrep -lf 'TextEdit|sleep 98765|PalworldRandomizer' | grep -v pgrep | tr '\n' ';')"
    echo "PROBE dock autohide: $(defaults read com.apple.dock autohide 2>&1 | tail -n 1)"
    echo "PROBE global setting: $(defaults read -g TrialLeftover 2>&1 | tail -n 1)"
    echo "PROBE app data: $(ls "$HOME/Library/Application Support" "$HOME/Library/WebKit" "$HOME/Library/Caches" 2>/dev/null | grep -i palworld | tr '\n' ';')"
    echo "PROBE dotnet: $(ls "$HOME/.dotnet" | tr '\n' ' ')"
    echo "PROBE temporary files: $(ls /tmp "$TMPDIR" | grep trial-leftover)"
    echo "PROBE git setting: $(git config --global trial.leftover)"
    for db in "$HOME/Library/Application Support/com.apple.TCC/TCC.db" "/Library/Application Support/com.apple.TCC/TCC.db"; do
        echo "PROBE permissions: $(sudo sqlite3 "$db" "select count(*), sum(client='trial.leftover') from access")"
    done
    echo "PROBE network settings: $(sudo shasum /Library/Preferences/com.apple.networkextension.plist)"
    echo "PROBE clean checkout: $(git status --short | tr '\n' ';')"
    set -e
fi

# Trial: hangs, with a process outside its group.
python3 -c 'import subprocess; subprocess.Popen(["sleep", "98766"], start_new_session=True)'
sleep 98765
packages=("scipy~=1.18.1" "psutil~=7.2.2" "tree-sitter~=0.27.0" "tree-sitter-rust~=0.24.2")

if [[ "$RUNNER_OS" == Linux ]]; then
    packages+=("PyGObject~=3.58.2")
fi

"$1" -m venv "$PIP_VENV"
scripts="$PIP_VENV/bin"

if [[ "$RUNNER_OS" == Windows ]]; then
    scripts="$PIP_VENV/Scripts"
fi

"$scripts/python" -m pip install --target "$PACKAGES" "${packages[@]}"
