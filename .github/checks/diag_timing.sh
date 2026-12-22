# Diagnostic only. Usage: bash .github/checks/diag_timing.sh <Windows, Windows-prewarmed, Linux or macOS> <python>
set -euo pipefail
python=$2
timing=.github/checks/platform-tests/start_timing.py
out="$GITHUB_WORKSPACE/timing"
case "$1" in
    Windows*)
        exe=.publish/Photino/Windows/PalworldRandomizer.Photino.exe
        powershell -NoProfile -Command "Get-MpComputerStatus | Select-Object RealTimeProtectionEnabled, AntivirusEnabled | Format-List" || true
        ls "/c/Program Files (x86)/Microsoft/EdgeWebView/Application" || true
        if [[ "$1" == Windows-prewarmed ]]; then
            started=$(date +%s.%N)
            find "/c/Program Files (x86)/Microsoft/EdgeWebView/Application" -type f -exec cat {} + > /dev/null
            echo "Read the WebView2 runtime's files in $(awk "BEGIN { print $(date +%s.%N) - $started }") seconds"
        fi
        WEBVIEW2_USER_DATA_FOLDER="$RUNNER_TEMP\\wv-a" "$python" -B "$timing" "$exe" 1 "$out" fresh-a
        WEBVIEW2_USER_DATA_FOLDER="$RUNNER_TEMP\\wv-b" "$python" -B "$timing" "$exe" 1 "$out" fresh-b
        WEBVIEW2_USER_DATA_FOLDER="$RUNNER_TEMP\\wv-b" "$python" -B "$timing" "$exe" 2 "$out" reuse-b
        "$python" -B "$timing" "$exe" 2 "$out" default uia
        PHOTINO_NO_SYMBOL_FONT=1 "$python" -B "$timing" "$exe" 2 "$out" no-font
        ;;
    *)
        exe=".publish/Photino/$1/PalworldRandomizer.Photino"
        "$python" -B "$timing" "$exe" 4 "$out" default
        PHOTINO_NO_SYMBOL_FONT=1 "$python" -B "$timing" "$exe" 3 "$out" no-font
        ;;
esac
