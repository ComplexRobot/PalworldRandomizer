# Usage: bash .github/checks/notices_cases.sh <browser or desktop> [python], after the publish of that app.
# Takes the line of one thing after the other out of a copy of the file Notices.txt of the app: a font, the flags, a
# NuGet package, an npm package, and in the desktop app a crate and the standard library of Rust. Fails when notices.py
# passes such a copy or does not name what is missing, or when it fails the file as the build made it.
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
fi

notices="$page/renderer/Notices.txt"
"$python" -B .github/checks/notices.py "$app" "$notices"

for name in "${names[@]}"; do
    grep -vE "^$name( [0-9.]+[^ ]*)? \\(" "$notices" > "$copy"

    if "$python" -B .github/checks/notices.py "$app" "$copy" > "$log" 2>&1; then
        echo "::error::notices.py passes a file without $name."
        exit 1
    fi

    if ! grep -qE "^$name([ /]|$)" "$log"; then
        sed 's/^::error::/planted: /' "$log"
        echo "::error::notices.py does not name $name, which is missing."
        exit 1
    fi

    echo "Without $name: fails and names it."
done
