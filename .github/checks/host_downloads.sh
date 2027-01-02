# Usage: bash .github/checks/host_downloads.sh <project or solution> [option of dotnet restore]...
# Gets side by side the packages that a build of the project with the desktop host needs: those of NuGet, those of npm
# and the crates. Each download ends and fails as download.sh says.
set -euo pipefail
source .github/checks/parallel_downloads.sh
start_packages "$@"
start "crates" fetch_crates
end_downloads
