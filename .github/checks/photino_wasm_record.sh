# Usage: bash .github/checks/photino_wasm_record.sh <publish folder> <log folder>
# Prints what the Photino on WebAssembly trial records for the runner's system, from what the job published and ran:
# each published file with its size in bytes and their total, the page files embedded in the executable, the version of
# the web engine that Photino uses there, the folders where the engine kept the page's storage after the start check,
# and the lines of the host-only code. Writes the same into the log folder as record.txt. Records only and fails only
# when the publish folder is missing.
set -euo pipefail
publish="$1"
logs="$2"
mkdir -p "$logs"
webview2_key='HKLM\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'

# Prints the version of the web engine: WebView2 on Windows, WebKitGTK on Linux and the system's WebKit on macOS.
engine() {
    case "$RUNNER_OS" in
        Windows) reg query "$webview2_key" //v pv | tr -d '\r' | awk '/pv/ { print "WebView2 Runtime " $3 }' ;;
        Linux) dpkg-query -W -f 'WebKitGTK ${Version} (libwebkit2gtk-4.1-0)\n' libwebkit2gtk-4.1-0 ;;
        macOS) echo "WebKit $(defaults read /System/Library/Frameworks/WebKit.framework/Resources/Info.plist \
            CFBundleVersion) on macOS $(sw_vers -productVersion)" ;;
    esac
}

# Prints the folders below the user's data folders that the engine changed in the last hour, two levels deep.
storage() {
    local roots
    case "$RUNNER_OS" in
        Windows) roots=("$LOCALAPPDATA/Palworld-Randomizer") ;;
        Linux) roots=("$HOME/.local/share" "$HOME/.cache") ;;
        macOS) roots=("$HOME/Library/WebKit" "$HOME/Library/Caches" "$HOME/Library/Application Support") ;;
    esac
    find "${roots[@]}" -maxdepth 3 -mmin -60 \( -iname '*photino*' -o -iname '*palworld*' -o -iname '*storage*' \) \
        2> /dev/null | sort || true
}

{
    echo "Published files, size in bytes:"
    (cd "$publish" && find . -type f -printf '%s %P\n' 2> /dev/null || find . -type f -exec stat -f '%z %N' {} +)
    echo "Total bytes: $(find "$publish" -type f -exec cat {} + | wc -c | tr -d ' ')"
    echo "Page files embedded in the executable, with the license texts beside their fonts and pictures:"
    (cd .publish/Browser/wwwroot && find . -type f ! -name '*.br' ! -name '*.gz' | sort | sed 's|^\./||')
    echo "Engine: $(engine)"
    echo "Storage the engine wrote:"
    storage
    echo "Host-only code, lines:"
    wc -l PalworldRandomizer.PhotinoWasm/*.cs PalworldRandomizer.PhotinoWasm/*.csproj \
        PalworldRandomizer.DomRenderer/Browser/photino-host.ts PalworldRandomizer.DomRenderer/Browser/window-buttons.css
} | tee "$logs/record.txt"
