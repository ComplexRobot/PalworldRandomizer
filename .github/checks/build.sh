set -euo pipefail
dotnet --version
dotnet build PalworldRandomizer.slnx -tl:off -v:minimal 2>&1 | tee "$RUNNER_TEMP/build.log"
