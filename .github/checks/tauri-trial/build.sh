# Usage: bash .github/checks/tauri-trial/build.sh <Windows, Linux or macOS>
# Publishes the trial's hosts for the system, prints how long the Rust build takes and how large each form is, and
# packs the published folders into hosts.tar.
set -euo pipefail
publish=.publish/Tauri
extension=""
root=$PWD

if [[ "$1" == Windows ]]; then
    extension=.exe
    root=$(cygpath -m "$PWD")
fi

# Publishes the app's .NET process alone into the folder in the first argument, with the options after it.
publish_app() {
    local folder=$1
    shift
    dotnet publish PalworldRandomizer.AppProcess -p:PublishProfile="$profile" -p:PublishHost=false \
        -p:PublishDir="$root/$publish/$folder/" "$@"
}

profile=$1
# The pages of the scroll and the drag test lie beside the app's page.
mkdir -p .build/Release/PalworldRandomizer.AppProcess/obj/page
cp .github/checks/tauri-trial/{rows,drag}.html .build/Release/PalworldRandomizer.AppProcess/obj/page/
bash .github/checks/desktop_publish.sh "$profile"
# The app's process first, so that the time of the whole host below holds little else than the Rust build.
publish_app app-shared
echo "::group::Tauri host, .NET not inside"
started=$SECONDS
dotnet publish PalworldRandomizer.AppProcess -p:PublishProfile="$profile" -p:PublishDir="$root/$publish/shared/"
echo "TIME publish with the Rust build, no cache: $((SECONDS - started)) s"
started=$SECONDS
dotnet publish PalworldRandomizer.AppProcess -p:PublishProfile="$profile" -p:PublishDir="$root/$publish/shared/"
echo "TIME publish again with nothing changed: $((SECONDS - started)) s"
echo "::endgroup::"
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
done

# One file, with .NET inside, from the same Rust build.
for form in inside inside-compressed; do
    started=$SECONDS
    app="$root/$publish/app-$form/PalworldRandomizer.AppProcess$extension"

    (cd PalworldRandomizer.Tauri && APP_PROCESS="$app" cargo build --release --locked --features one-file \
        --target-dir ../.build/Release/PalworldRandomizer.AppProcess/obj/cargo)
    mkdir -p "$publish/one-file-$form"
    cp ".build/Release/PalworldRandomizer.AppProcess/obj/cargo/release/PalworldRandomizer$extension" \
        "$publish/one-file-$form/"
    echo "TIME Rust build of the one-file form: $((SECONDS - started)) s"
done

echo "SIZES in bytes:"
find .publish -type f -exec wc -c {} + | sort -k 2
# A relative name, because tar takes the drive of a Windows path for a host.
tar -cf hosts.tar .publish
