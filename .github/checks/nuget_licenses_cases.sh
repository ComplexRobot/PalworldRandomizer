# Usage: bash .github/checks/nuget_licenses_cases.sh. Runs nuget_licenses.sh once for each case below, undoes the case
# with git and keeps each run's log apart:
# - a package of the core under MPL-1.1, which is not on the list, fails;
# - the same package as a tool that only builds the app's process passes;
# - a package of the core whose metadata only links to its license fails;
# - a package source behind a port of this computer on which nothing listens passes with a warning;
# - a package source that does not exist fails.
# A case prints each of its lines exactly once. Prints each run's log and each case that did not end as it must, and
# exits 1 when there was one. GitHub reads no annotation from the logs of the cases, so that the run shows no planted
# package as one of the project.
set -uo pipefail
cases_folder="$RUNNER_TEMP/nuget-licenses-cases"
checked=nuget_licenses.sh
source .github/checks/cases.sh
source .github/checks/csharp_project_list.sh
versions=Directory.Packages.props
planted=("$core" "$app_process" "$versions")
place="file=$versions,title=License of a NuGet package"
check=(bash .github/checks/nuget_licenses.sh)
license=https://raw.githubusercontent.com/haf/DotNetZip.Semverd/master/LICENSE
list="which is not on the list in PalworldRandomizer.Tauri/deny.toml."

# Adds the package in the second argument, in the version in the third, to the project in the first, before its first
# reference of the kind in the fourth. The fifth argument holds further attributes of the package.
add_package() {
    sed -i "0,/<$4 /s||<PackageReference Include=\"$2\"${5:-} />\n        &|" "$1"
    sed -i "0,/<PackageVersion /s||<PackageVersion Include=\"$2\" Version=\"$3\" />\n        &|" "$versions"
}

# Has the next case restore from the package source in the argument, with no package on this computer yet.
restore_from() {
    check_command=(env RestoreSources="$1" NUGET_PACKAGES="$cases_folder/packages" "${check[@]}")
}

echo "::stop-commands::nuget-licenses-cases"
check_command=("${check[@]}")
add_package "$core" UTF.Unknown 2.8.0 PackageReference
run_planted_case "Package under a license that is not on the list" fail planted \
    "::error $place::UTF.Unknown 2.8.0 has MPL-1.1, $list"
add_package "$app_process" UTF.Unknown 2.8.0 ProjectReference ' PrivateAssets="all"'
run_planted_case "Tool that only builds the program" pass planted
add_package "$core" DotNetZip 1.16.0 PackageReference
run_planted_case "Package without a license in its metadata" fail planted \
    "::error $place::DotNetZip 1.16.0 has $license, $list"
restore_from https://localhost:9/index.json
run_planted_case "Package source out of reach" pass clean \
    "::warning::A network fault kept this run from the NuGet packages. It judged no license of them."
restore_from https://api.nuget.org/v3/missing.json
run_planted_case "Package source that does not exist" fail clean \
    "::error::This run could not fetch the NuGet packages."
echo "::nuget-licenses-cases::"

end_cases "cases of nuget_licenses.sh" \
    "Every case of nuget_licenses.sh passed or failed as it must, with each line once."
