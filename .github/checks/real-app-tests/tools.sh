# Usage: bash .github/checks/real-app-tests/tools.sh <folder with the files of native_part.sh> [<folder with the app>]
# Gets a machine ready for the tests of the real app. Makes the programs in both folders ones that can run, and writes
# the made-up files of the game into the folder files of the first one. On macOS, mac_tools.sh does the rest. On
# Windows, has the web view of the app open a port, over which the tests reach its page. An app with the rights of an
# administrator, as on the machines of GitHub, takes no variable for that. Also has Windows keep a dump of a crash.
set -euo pipefail
tools=$1

# An artifact of GitHub loses the right to run.
for folder in "$@"; do
    chmod +x "$folder"/*
done

python3 -B "$(dirname "$0")/../made_up_game_files.py" "$tools/files"

case $(uname -s) in
    Linux)
        ;;
    Darwin)
        bash "$(dirname "$0")/mac_tools.sh" "$tools"
        ;;
    *)
        # Git Bash would take the slash of an option for the start of a path.
        MSYS_NO_PATHCONV=1 reg.exe add 'HKLM\SOFTWARE\Policies\Microsoft\Edge\WebView2\AdditionalBrowserArguments' \
            /v PalworldRandomizer.exe /t REG_SZ /d "--remote-debugging-port=0" /f

        # Windows then writes a small dump of each of the two programs that crashes, which WindowsStateSource.ts reads.
        dumps=$(cygpath --windows --absolute "$tools/crash-dumps")

        for program in PalworldRandomizer.exe PalworldRandomizer.AppProcess.exe; do
            key="HKLM\\SOFTWARE\\Microsoft\\Windows\\Windows Error Reporting\\LocalDumps\\$program"
            MSYS_NO_PATHCONV=1 reg.exe add "$key" /v DumpFolder /t REG_EXPAND_SZ /d "$dumps" /f
            MSYS_NO_PATHCONV=1 reg.exe add "$key" /v DumpType /t REG_DWORD /d 1 /f
        done
        ;;
esac
