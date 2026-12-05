set -euo pipefail
tmp=$(cygpath -u "$RUNNER_TEMP")
dotnet --list-sdks
echo "SDK in use:"
dotnet --version
dotnet build PalworldRandomizer.slnx -tl:off -v:minimal 2>&1 | tee "$tmp/build.log"
