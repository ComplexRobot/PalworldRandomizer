# Usage: bash .github/checks/wails-trial/build.sh <Windows, Linux or macOS>
# Publishes the trial's hosts for the system, prints how long the Go build takes with and without Go's caches and how
# large each form is, and packs the published folders into hosts.tar.
set -euo pipefail
profile=$1
publish=.publish/Wails
host=PalworldRandomizer.Wails
extension=""
root=$PWD
link="-s -w"

if [[ "$profile" == Windows ]]; then
    extension=.exe
    root=$(cygpath -m "$PWD")
    link="$link -H windowsgui"
fi

# Runs the command after the first argument and prints how long it took under that name.
timed() {
    local name=$1 started=$SECONDS
    shift
    "$@"
    echo "TIME $name: $((SECONDS - started)) s"
}

# Publishes the app's .NET process alone into the folder in the first argument, with the options after it.
publish_app() {
    local folder=$1
    shift
    dotnet publish PalworldRandomizer.AppProcess -p:PublishProfile="$profile" -p:PublishHost=false \
        -p:PublishDir="$root/$publish/$folder/" "$@"
}

# Builds the host with the tags in the second argument into the folder in the first, with the linker flags after them.
build_host() {
    (cd "$host" && go build -trimpath -tags "$2" -ldflags "$link ${3:-}" -o "../$publish/$1/PalworldRandomizer$extension")
}

bash .github/checks/desktop_publish.sh "$profile"
dotnet publish .github/checks/wails-trial/rows-window -p:PublishProfile="$profile" --self-contained true
# The app's process first, so that the time of the whole host below holds little else than the Go build.
publish_app app-shared
timed "publish with the Go build, with the caches as the runner restored them" dotnet publish \
    PalworldRandomizer.AppProcess -p:PublishProfile="$profile" -p:PublishDir="$root/$publish/shared/"
timed "publish again with nothing changed" dotnet publish PalworldRandomizer.AppProcess \
    -p:PublishProfile="$profile" -p:PublishDir="$root/$publish/shared/"
publish_app app-inside --self-contained true
publish_app app-inside-compressed --self-contained true -p:EnableCompressionInSingleFile=true
dotnet publish PalworldRandomizer.Photino -p:PublishProfile="$profile" --self-contained true \
    -p:PublishDir="$root/.publish/Photino/inside/"
dotnet publish PalworldRandomizer.Photino -p:PublishProfile="$profile" --self-contained true \
    -p:EnableCompressionInSingleFile=true -p:PublishDir="$root/.publish/Photino/inside-compressed/"

for form in inside inside-compressed; do
    mkdir -p "$publish/$form"
    cp "$publish/app-$form/PalworldRandomizer.AppProcess$extension" "$publish/$form/"
    cp "$publish/shared/PalworldRandomizer$extension" "$publish/$form/"

    # One file, with .NET inside.
    app="$publish/app-$form/PalworldRandomizer.AppProcess$extension"
    mkdir -p "$host/AppProcess"
    cp "$app" "$host/AppProcess/app"
    build_host "one-file-$form" production,one_file "-X main.appKey=$(git hash-object "$app")"
done

if [[ "$profile" == Linux ]]; then
    build_host gtk3 production,gtk3
    cp "$publish/inside/PalworldRandomizer.AppProcess" "$publish/gtk3/"
fi

if [[ "$profile" == macOS ]]; then
    echo "Lowest macOS of the Wails host and of Photino's:"
    for file in "$publish/inside/PalworldRandomizer" .publish/Photino/inside/PalworldRandomizer.Photino; do
        otool -l "$file" | grep -A 4 LC_BUILD_VERSION | grep minos
    done
fi

if [[ "$profile" == Linux ]]; then
    echo "Newest glibc that the Wails host needs, and its libraries:"
    objdump -T "$publish/inside/PalworldRandomizer" | grep -oE 'GLIBC_[0-9.]+' | sort -uV | tail -n 1
    objdump -p "$publish/inside/PalworldRandomizer" | grep NEEDED
fi

echo "SIZES in bytes:"
find .publish -type f -exec wc -c {} + | sort -k 2
# A relative name, because tar takes the drive of a Windows path for a host.
tar -cf hosts.tar .publish

go clean -cache
timed "Go build without what Go compiled before" build_host timing production
go clean -cache -modcache
timed "Go build without any cache, packages downloaded too" build_host timing production
timed "Go build with nothing changed" build_host timing production
touch "$host/host.go"
echo "// Changed." >> "$host/host.go"
timed "Go build after a change of one file" build_host timing production
