set -euo pipefail
dotnet --version
dotnet build PalworldRandomizer.slnx -tl:off -v:minimal
