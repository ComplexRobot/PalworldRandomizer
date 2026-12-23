# Usage: bash .github/checks/nuget_faults_cases.sh. Runs nuget_faults.sh once for each case below, each planted as a
# package of the core, which the other projects of the app use too, undoes the case with git and keeps each run's log
# apart:
# - a package with a known fault passes with one warning;
# - a package that does not exist fails.
# Prints each run's log and each case that did not end as it must, and exits 1 when there was one. GitHub reads no
# annotation from the logs of the cases, so that the run shows no planted fault as one of the project.
set -uo pipefail
cases_folder="$RUNNER_TEMP/nuget-faults-cases"
checked=nuget_faults.sh
source .github/checks/cases.sh
source .github/checks/csharp_project_list.sh
versions=Directory.Packages.props
planted=("$core" "$versions")
check_command=(bash .github/checks/nuget_faults.sh)
advisory="a known high severity vulnerability, https://github.com/advisories/GHSA-xhg6-9j5j-w4vf"

# Adds the package in the first argument to the core, in the version in the second.
add_package() {
    sed -i "0,/<PackageReference /s||<PackageReference Include=\"$1\" />\n        &|" "$core"
    sed -i "0,/<PackageVersion /s||<PackageVersion Include=\"$1\" Version=\"$2\" />\n        &|" "$versions"
}

echo "::stop-commands::nuget-faults-cases"
add_package DotNetZip 1.16.0
run_planted_case "Package with a known fault" pass planted \
    "::warning file=$versions,title=Known fault in a NuGet package::Package 'DotNetZip' 1.16.0 has $advisory"
add_package PalworldRandomizer.Missing 1.0.0
run_planted_case "Package that does not exist" fail planted
echo "::nuget-faults-cases::"

end_cases "cases of nuget_faults.sh" "Every case of nuget_faults.sh passed or failed as it must, with its line once."
