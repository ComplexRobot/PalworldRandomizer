# Usage: bash .github/checks/photino_facts.sh <Windows, Linux or macOS>
# Prints, for the desktop host trial of #161, the files and the size of the published Photino host and of the published
# Avalonia app, the version of the system web view that the host runs in, and on Linux and macOS the libraries that
# Photino's native library loads, read from the copy in the NuGet cache that publishing bundled.
set -euo pipefail
webview2='HKLM:\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'

for folder in ".publish/Photino/$1" ".publish/$1"; do
    echo "Files in $folder:"
    ls -l "$folder"
    du -sk "$folder"
done

case "$1" in
    Windows) runtime=win-x64 ;;
    Linux) runtime=linux-x64 ;;
    macOS) runtime=osx-arm64 ;;
esac

native=$(find "$HOME/.nuget/packages/photino.native" -path "*$runtime*" -name 'Photino.Native.*' | head -n 1)
echo "Photino's native library: $native"

case "$1" in
    Windows)
        powershell -NoProfile -Command "'WebView2 Runtime ' + (Get-ItemProperty '$webview2').pv" ||
            echo "The registry holds no version of the WebView2 Runtime."
        ;;
    Linux)
        dpkg-query -W libwebkit2gtk-4.1-0 libgtk-3-0t64 libnotify4
        ldd "$native"
        ;;
    macOS)
        sw_vers
        echo "WebKit $(defaults read /System/Library/Frameworks/WebKit.framework/Resources/Info.plist CFBundleVersion)"
        otool -L "$native"
        ;;
esac