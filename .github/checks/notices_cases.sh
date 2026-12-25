# Usage: bash .github/checks/notices_cases.sh <browser or desktop> [python], after the publish of that app.
# Takes the line of one thing after the other out of a copy of the file Notices.txt of the app: a font, the flags, a
# NuGet package, an npm package, in the desktop app three crates and Rust's standard library, and in the browser app
# each part of the .NET runtime that the notices of .NET leave out. Fails when notices.py passes such a copy or does not
# name what is missing, or when it fails the file as the build made it. Then names another version of the .NET runtime
# in a copy of the file of the browser app, and fails when notices.py fails that copy or does not warn of the version.
# Does the same with the version of Blake3 in the desktop app, for which notices.py has to fail and say what to change.
set -euo pipefail
app="$1"
python="${2:-python3}"
page=".publish/Browser/wwwroot"
names=("Fonts/Inter" "Pictures/Flags" "CUE4Parse" "react-dom")
copy="$RUNNER_TEMP/planted-notices.txt"
log="$RUNNER_TEMP/planted-notices.log"

if [[ "$app" == desktop ]]; then
    page=".build/Release/PalworldRandomizer.AppProcess/obj/page"
    names+=("tauri" "Rust standard library" "blake3 1.8.2" "arrayref 0.3.9")
else
    names+=("Emscripten" "musl" "compiler-rt" "libc++" "libc++abi" "libunwind" "dlmalloc" "NetBSD bsearch"
        "Boehm GC" "giconv of Mono" "JSIL" "wasm-feature-detect")
fi

notices="$page/Assets/Notices.txt"
"$python" -B .github/checks/notices.py "$app" "$notices"

for name in "${names[@]}"; do
    pattern="${name//+/[+]}"
    grep -vE "^$pattern( [0-9.]+[^ ]*)? \\(" "$notices" > "$copy"

    if "$python" -B .github/checks/notices.py "$app" "$copy" > "$log" 2>&1; then
        echo "::error::notices.py passes a file without $name."
        exit 1
    fi

    if ! grep -qE "^$pattern([ /]|$)" "$log"; then
        sed 's/^::error::/planted: /' "$log"
        echo "::error::notices.py does not name $name, which is missing."
        exit 1
    fi

    echo "Without $name: fails and names it."
done

if [[ "$app" == desktop ]]; then
    sed -E 's/^Blake3 \S+ \(/Blake3 0.0.0 (/' "$notices" > "$copy"

    if "$python" -B .github/checks/notices.py "$app" "$copy" > "$log" 2>&1 \
        || ! grep -q "^The desktop app now ships Blake3 0\.0\.0, .* BLAKE3 and UNIX_BLAKE3 " "$log"; then
        sed 's/^::/planted: /' "$log"
        echo "::error::notices.py passes a file with another version of Blake3 or does not say what to change."
        exit 1
    fi

    echo "With another version of Blake3: fails and says what to change."
fi

if [[ "$app" == browser ]]; then
    sed -E 's/^(Microsoft\.NETCore\.App\.Runtime\.Mono\.\S+) \S+ \(/\1 0.0.0 (/' "$notices" > "$copy"

    if ! "$python" -B .github/checks/notices.py "$app" "$copy" > "$log" 2>&1 \
        || ! grep -q "^::warning .*The browser app now ships \.NET 0\.0\.0," "$log"; then
        sed 's/^::/planted: /' "$log"
        echo "::error::notices.py fails a file with another version of .NET or does not warn of it."
        exit 1
    fi

    echo "With another version of .NET: passes and warns of it."
fi
