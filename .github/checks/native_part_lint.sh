# Usage: bash .github/checks/native_part_lint.sh, with the packages of rust_syntax.py from PyPI on the PYTHONPATH, the
# headers of WebKitGTK and the Rust target of each system below.
# Lints the native part of the tests of the real app for each system, and looks for private names that nothing uses
# there. One machine with Linux does that for all systems, because no lint needs the linker of the system. Runs every
# check, and exits 1 when one failed.
set -uo pipefail
package=.github/checks/real-app-tests/native
folder=$PWD/.build/native-part-lint
failed=0

for target in x86_64-unknown-linux-gnu x86_64-pc-windows-msvc aarch64-apple-darwin; do
    echo "::group::$target"
    (cd "$package" && cargo clippy --release --locked --target "$target" --target-dir "$folder") || failed=1
    python3 -B .github/checks/rust_unused.py "$package" "$folder" "$target" || failed=1
    echo "::endgroup::"
done

exit "$failed"
