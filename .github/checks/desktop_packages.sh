# Usage: bash .github/checks/desktop_packages.sh <Python>
# Installs the packages from PyPI that the parts host, start and desktop of system_checks.py need, for the given Python
# into the folder PACKAGES: SciPy and psutil for desktop_speed.py, and Tree-sitter and its grammar of Rust for
# rust_unused.py, in the versions that PythonPackages.txt gives them. Installs them with the pip of a virtual
# environment that it makes in the folder PIP_VENV, because the Pythons of the systems take no packages themselves.
set -euo pipefail
packages=(scipy psutil tree-sitter tree-sitter-rust)

"$1" -m venv "$PIP_VENV"
scripts="$PIP_VENV/bin"

if [[ "$RUNNER_OS" == Windows ]]; then
    scripts="$PIP_VENV/Scripts"
fi

"$scripts/python" -m pip install --target "$PACKAGES" --constraint .github/checks/PythonPackages.txt "${packages[@]}"
