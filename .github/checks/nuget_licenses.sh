# Usage: bash .github/checks/nuget_licenses.sh
# Fails on each NuGet package that a user gets under a license that is not on the list in
# PalworldRandomizer.Tauri/deny.toml, and names it in an error annotation with its version and license.
#
# A user gets the packages that NuGet resolves for the two programs, the app's process of the desktop app and the
# browser app, themselves or through another package. A package that only builds a program, which PrivateAssets="all"
# marks as it does for each GlobalPackageReference, is not judged, and neither are the projects of the checks and tests.
#
# nuget-license reads the license from the metadata of the package, or compares the license file in it with the texts
# of SPDX. NuGetLicenses.json names the packages whose metadata only links to a license, each in one version, with the
# license that the linked file states. That license must be on the list as well.
#
# Restores the programs in Debug, which needs no WebAssembly build tools for the browser app.
set -euo pipefail
export Configuration=Debug
source .github/checks/csharp_project_list.sh
source .github/checks/library_licenses.sh
tools="$RUNNER_TEMP/nuget-license"
report="$RUNNER_TEMP/nuget-licenses.json"
programs="$RUNNER_TEMP/programs.json"

for program in "$app_process" "$browser"; do
    fetch "the NuGet packages" dotnet restore "$program" "${quiet[@]}"
done

if [[ ! -x "$tools/nuget-license" ]]; then
    fetch "the tool that judges the NuGet packages" \
        dotnet tool install nuget-license --version 4.0.21 --tool-path "$tools"
fi

rm -f "$report"
jq -n '$ARGS.positional' --args "$app_process" "$browser" > "$programs"
"$tools/nuget-license" --json-input "$programs" --include-transitive --exclude-publish-false \
    --allowed-license-types "$(allowed_licenses | jq -r 'join(";")')" \
    --override-package-information .github/checks/NuGetLicenses.json --output Json --file-output "$report" || true

if [[ ! -s "$report" ]] || jq -e 'length == 0' "$report" > /dev/null; then
    echo "::error::nuget-license judged no package."
    exit 1
fi

jq -r '.[] | "\(.PackageId) \(.PackageVersion): \(.License // "no license")"' "$report"
jq -r '.[] | select(.ValidationErrors) | "\(.PackageId) \(.PackageVersion) has \(.License // "no license")"' "$report" |
    refuse "a NuGet package" Directory.Packages.props
echo "Each of the $(jq length "$report") NuGet packages that a user gets has a license on the list."
