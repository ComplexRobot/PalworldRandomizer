# Usage: bash .github/checks/desktop_packages.sh <Python>
# Installs the packages of the desktop start's steps from PyPI for the given Python into the folder PACKAGES: SciPy and
# psutil for desktop_speed.py, Tree-sitter and its grammar of Rust for rust_unused.py, and on Linux PyGObject for the
# driver, in the versions that PythonPackages.txt gives them. Installs them with the pip of a virtual environment that
# it makes in the folder PIP_VENV, because the Pythons of the systems take no packages themselves.
set -euo pipefail
packages=(scipy psutil tree-sitter tree-sitter-rust)

if [[ "$RUNNER_OS" == Linux ]]; then
    packages+=(PyGObject)
fi

"$1" -m venv "$PIP_VENV"
scripts="$PIP_VENV/bin"

if [[ "$RUNNER_OS" == Windows ]]; then
    scripts="$PIP_VENV/Scripts"
fi

"$scripts/python" -m pip install --target "$PACKAGES" --constraint .github/checks/PythonPackages.txt "${packages[@]}"
