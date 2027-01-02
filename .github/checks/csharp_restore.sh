# Usage: bash .github/checks/csharp_restore.sh
# Restores the C# projects that restore_projects of csharp_project_list.sh names, so that NuGet has their packages.
set -euo pipefail
source .github/checks/csharp_project_list.sh
restore_projects
