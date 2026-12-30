# Usage: bash .github/checks/real-app-tests/mac_tools.sh <folder> <App or Safari>
# Compiles the native parts of the tests on a Mac into the folder, for the desktop app or for Safari, and writes the
# made-up files of the game into its folder files.
set -euo pipefail
here=$(dirname "$0")
tools=$1
mkdir -p "$tools"
compile() { clang -O1 -Wall -Werror -fobjc-arc -framework AppKit "$@"; }
python3 -B "$here/../made_up_game_files.py" "$tools/files" &
files=$!
compile -o "$tools/DragSource" "$here/mac/DragSource.m" &
source=$!

if [ "$2" = Safari ]; then
    compile -framework Carbon -o "$tools/SafariHelper" "$here/safari/SafariHelper.m" "$here/mac/MacInput.m"
else
    compile -framework Carbon -framework WebKit -dynamiclib -o "$tools/MacProbe.dylib" "$here/mac/MacProbe.m" \
        "$here/mac/MacInput.m"
fi

wait "$files"
wait "$source"
