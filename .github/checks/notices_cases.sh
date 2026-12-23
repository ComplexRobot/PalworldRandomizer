# Usage: bash .github/checks/notices_cases.sh <browser or desktop> [python], after the publish of that app.
# Takes the line of one thing after the other out of a copy of the file Notices.txt of the app: a font, the flags, a
# NuGet package, an npm package, in the desktop app a crate and the standard library of Rust, and in the browser app
# each part of the .NET runtime that the notices of .NET leave out. Fails when notices.py passes such a copy or does not
# name what is missing, or when it fails the file as the build made it.
set -euo pipefail
app="$1"
python="${2:-python3}"
page=".publish/Browser/wwwroot"
names=("Fonts/Inter" "Pictures/Flags" "CUE4Parse" "react-dom")
copy="$RUNNER_TEMP/planted-notices.txt"
log="$RUNNER_TEMP/planted-notices.log"

if [[ "$app" == desktop ]]; then
    page=".build/Release/PalworldRandomizer.AppProcess/obj/page"
    names+=("tauri" "Rust standard library")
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
