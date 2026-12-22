# Usage: bash .github/checks/ui-trial/prepare.sh <Python>
# Installs the packages of the trial's driver from PyPI for the given Python into the folder PACKAGES.
set -euo pipefail
packages=("psutil~=7.2.2")

case "$RUNNER_OS" in
    Linux) packages+=("PyGObject~=3.58.2") ;;
    Windows) packages+=("Pillow~=13.0" "uiautomation" "comtypes") ;;
    macOS) packages+=("pyobjc-framework-ApplicationServices") ;;
esac

"$1" -m venv "$PIP_VENV"
scripts="$PIP_VENV/bin"

if [[ "$RUNNER_OS" == Windows ]]; then
    scripts="$PIP_VENV/Scripts"
fi

"$scripts/python" -m pip install --target "$PACKAGES" "${packages[@]}"
chmod +x "$TRIAL_WINDOW" || true
