# Usage: bash .github/checks/desktop_packages.sh <Python>
# Installs the packages of the desktop start's steps from PyPI for the given Python into the folder PACKAGES: SciPy for
# desktop_speed.py, psutil for it, the driver and the live tests, Tree-sitter and its grammar of Rust for
# rust_unused.py, and on macOS Pillow for the pictures of the live tests, in the versions that PythonPackages.txt gives
# them. Installs them with the pip of a virtual environment that it makes in the folder PIP_VENV, because the Pythons of
# the systems take no packages themselves.
set -euo pipefail
packages=(scipy psutil tree-sitter tree-sitter-rust)

if [[ "$RUNNER_OS" == macOS ]]; then
    packages+=(Pillow)
fi

"$1" -m venv "$PIP_VENV"
scripts="$PIP_VENV/bin"

if [[ "$RUNNER_OS" == Windows ]]; then
    scripts="$PIP_VENV/Scripts"
fi

"$scripts/python" -m pip install --target "$PACKAGES" --constraint .github/checks/PythonPackages.txt "${packages[@]}"
