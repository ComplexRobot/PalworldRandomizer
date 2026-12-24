# Usage: bash .github/checks/nuget_faults.sh
# Restores the solution, the csharp-rules tool and the C# tests in Debug. NuGet then compares each package that a
# project uses, itself or through another package, with the faults that nuget.org knows, and writes a warning from
# NU1901 to NU1904 for each into the assets file of the project. Prints each of these warnings once, whatever the number
# of projects that use the package, as an annotation with the package, its version, how severe the fault is and its
# advisory, and passes. When NuGet could not fetch the list of the known faults, which it writes as the warning NU1900,
# prints a warning annotation and passes as well. Fails when a restore fails and when no restore wrote an assets file.
set -euo pipefail
source .github/checks/csharp_project_list.sh
source .github/checks/library_faults.sh
restore_projects
assets=(.build/Debug/*/obj/project.assets.json)
jq -r '.logs[]? | select(.code | test("^NU190[1-4]$")) | .message' "${assets[@]}" |
    warn_of_faults "a NuGet package" Directory.Packages.props

if jq -e -n 'any(inputs.logs[]?; .code == "NU1900")' "${assets[@]}" > /dev/null; then
    echo "::warning::A network fault kept NuGet from the known faults. This run did not compare each package with them."
else
    echo "NuGet compared the packages of ${#assets[@]} projects with the known faults."
fi
