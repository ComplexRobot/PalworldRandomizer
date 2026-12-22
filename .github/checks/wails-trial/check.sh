# Usage: bash .github/checks/wails-trial/check.sh
# Compiles the Go code of the desktop host for all three systems on Linux, with an empty page, and vets it.
set -euo pipefail
cd PalworldRandomizer.Wails
mkdir -p Page
cp ../PalworldRandomizer.DomRenderer/Page/index.html Page/
unformatted=$(gofmt -l .)

if [[ -n "$unformatted" ]]; then
    echo "::error::gofmt would change: $unformatted"
    exit 1
fi

status=0
echo "Windows:"
GOOS=windows go vet -unsafeptr=false -tags production . || status=1
echo "macOS, with the backend of Wails that needs no C compiler:"
GOOS=darwin GOARCH=arm64 CGO_ENABLED=0 go vet -tags production,purego . || status=1
echo "Linux with GTK 4:"
go vet -tags production . || status=1
echo "Linux with GTK 3:"
go vet -tags production,gtk3 . || status=1
echo "Lines of the host's own code, without empty lines and comments:"
for file in *.go *.c; do
    echo "$(grep -vcE '^\s*($|//)' "$file") $file"
done
exit "$status"
