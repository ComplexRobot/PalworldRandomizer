# Usage: bash .github/checks/real-app-tests/linux_tools.sh <folder>
# Compiles the native parts of the tests of the real app on Linux into the folder, Probe.so and DragSource, and writes
# the made-up files of the game into its folder files. Needs a compiler, the headers of X11 and XTEST and GTK 3.
set -euo pipefail
here=$(dirname "$0")
tools=$1
mkdir -p "$tools"
python3 -B "$here/../made_up_game_files.py" "$tools/files"
# The app has loaded the libraries of GTK that the probe calls, and the probe finds them there.
gcc -O1 -Wall -Werror -shared -fPIC -Wl,-z,lazy -o "$tools/Probe.so" "$here/linux/Probe.c" -lX11 -lXtst
gcc -O1 -Wall -Werror -o "$tools/DragSource" "$here/linux/DragSource.c" -l:libgtk-3.so.0 -l:libgdk-3.so.0 \
    -l:libglib-2.0.so.0 -l:libgobject-2.0.so.0