# Usage: bash .github/checks/tauri-trial/prepare.sh <Python>
# Unpacks the published hosts and installs the Python packages of the measurements into the folder PACKAGES.
set -euo pipefail
tar -xf hosts.tar
packages=("psutil~=7.2.2" "Pillow~=13.0")

if [[ "$RUNNER_OS" == Linux ]]; then
    packages+=("PyGObject~=3.58.2" "python-xlib")
fi

"$1" -m venv "$PIP_VENV"
scripts="$PIP_VENV/bin"

if [[ "$RUNNER_OS" == Windows ]]; then
    scripts="$PIP_VENV/Scripts"
fi

"$scripts/python" -m pip install --quiet --target "$PACKAGES" "${packages[@]}"
