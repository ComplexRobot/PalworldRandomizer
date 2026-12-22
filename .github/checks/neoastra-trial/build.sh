# Usage: bash .github/checks/neoastra-trial/build.sh <Windows, Linux or macOS>
# Publishes the hosts on NeoAstra and on Photino for the system in each form, prints how large each is and packs the
# published folders into hosts.tar.
set -euo pipefail
profile=$1
root=$PWD

if [[ "$profile" == Windows ]]; then
    root=$(cygpath -m "$PWD")
fi

# Publishes the project in the first argument in the form in the second one, with the options after them.
publish() {
    local project=$1 form=$2 name
    shift 2
    name=${project##*.}
    echo "::group::$name, $form"
    dotnet publish "$project" -p:PublishProfile="$profile" -p:TreatWarningsAsErrors=false \
        -p:PublishDir="$root/.publish/$name/$form/" "$@"
    echo "::endgroup::"
}

dotnet --version
publish PalworldRandomizer.NeoHost shared
bash .github/checks/desktop_publish.sh "$profile"

for project in PalworldRandomizer.NeoHost PalworldRandomizer.Photino; do
    publish "$project" inside --self-contained true
    publish "$project" inside-compressed --self-contained true -p:EnableCompressionInSingleFile=true
    publish "$project" inside-jit --self-contained true -p:PublishReadyToRun=false
done

publish PalworldRandomizer.NeoHost two-files --self-contained true -p:IncludeNativeLibrariesForSelfExtract=false
publish PalworldRandomizer.NeoHost native --self-contained true -p:PublishAot=true -p:PublishSingleFile=false \
    -p:PublishReadyToRun=false || echo "::warning::The native form of .NET does not build."

if [[ "$profile" == Linux ]]; then
    dotnet publish .github/checks/neoastra-trial/scroll-photino -p:PublishProfile="$profile" --self-contained true \
        -p:TreatWarningsAsErrors=false
fi

# Finds what does not build for macOS before a macOS machine is asked for.
if [[ "$profile" == Linux ]]; then
    dotnet publish PalworldRandomizer.NeoHost -p:PublishProfile=macOS -p:TreatWarningsAsErrors=false \
        --self-contained true -p:PublishDir="$RUNNER_TEMP/mac/"
fi

echo "SIZES in bytes:"
find .publish -type f -exec wc -c {} + | sort -k 2
# A relative name, because tar takes the drive of a Windows path for a host.
tar -cf hosts.tar .publish
