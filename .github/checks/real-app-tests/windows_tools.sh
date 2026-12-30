# Usage: bash .github/checks/real-app-tests/windows_tools.sh <folder>
# Compiles the native part of the tests of the real app on Windows, Helper.exe, into the folder, writes the made-up
# files of the game into its folder files, and has the web view of the app open a port, over which the tests reach its
# page. An app with the rights of an administrator, as on the machines of GitHub, takes no variable for that. Needs the
# compiler of MinGW.
set -euo pipefail
here=$(dirname "$0")
tools=$1
mkdir -p "$tools"
python -B "$here/../made_up_game_files.py" "$tools/files"
gcc -O1 -Wall -Werror -o "$tools/Helper.exe" "$here/windows/Helper.c" -lole32 -loleaut32 -lshell32 -luuid -luser32
# Git Bash would take the slash of an option for the start of a path.
MSYS_NO_PATHCONV=1 reg.exe add 'HKLM\SOFTWARE\Policies\Microsoft\Edge\WebView2\AdditionalBrowserArguments' \
    /v PalworldRandomizer.exe /t REG_SZ /d "--remote-debugging-port=0" /f