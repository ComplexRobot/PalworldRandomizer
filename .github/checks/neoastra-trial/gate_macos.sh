# Usage: bash .github/checks/neoastra-trial/gate_macos.sh <folder of the NeoAstra sources>
# Builds the native library of NeoAstra for macOS 15 on Apple silicon, runs its own tests, prints the least system that
# the shipped library and the built one ask for, and starts the gate program with each. Puts the library into the
# folder native. Fails when the built one asks for a newer system than macOS 15 or shows no page.
set -uo pipefail
sources=$1
shipped="$sources/src/NeoAstra.Core/runtimes/osx-arm64/native/libneoastra_native.dylib"
built="$sources/build-15/libneoastra_native.dylib"
sw_vers
xcodebuild -version

# The least system that the library asks for.
least() {
    xcrun vtool -show-build "$1" | awk '$1 == "minos" { print $2 }'
}

# Runs the program and ends it after 60 seconds.
start() {
    perl -e 'alarm 60; exec @ARGV' "$@"
}

command -v ninja || brew install ninja
(cd "$sources" && cmake --preset macos-arm64-release -B build-15 -DCMAKE_OSX_DEPLOYMENT_TARGET=15.0 &&
    cmake --build build-15 --config Release) || exit 1
ctest --test-dir "$sources/build-15" --build-config Release --output-on-failure --timeout 90
echo "GATE tests of the library: exit code $?"
echo "GATE least system: shipped $(least "$shipped"), built $(least "$built")"
mkdir -p native
cp -L "$built" native/
wc -c native/*
dotnet publish .github/checks/neoastra-trial/gate -c Release -r osx-arm64 -o "$RUNNER_TEMP/gate" || exit 1
export DOTNET_ROOT="${DOTNET_ROOT:-$HOME/.dotnet}"
used=$(find "$RUNNER_TEMP/gate" -name 'libneoastra_native.dylib')
echo "GATE library of the package: least system $(least "$used"), same file as the shipped one: $(cmp "$used" "$shipped" &&
    echo yes)"
DYLD_PRINT_LIBRARIES=1 start "$RUNNER_TEMP/gate/Gate" 2>&1 | grep -E 'neoastra|Page loaded'
echo "GATE start with the shipped library: exit code $?"
NEOASTRA_NATIVE_LIBRARY="$PWD/native/libneoastra_native.dylib" start "$RUNNER_TEMP/gate/Gate"
status=$?
echo "GATE start with the built library: exit code $status"

if [[ "$(least "$built")" != 15.0 ]] || ((status != 0)); then
    echo "::error::Gate: the built library does not work on macOS 15."
    exit 1
fi
