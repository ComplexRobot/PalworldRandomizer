# Replays the binary log of the parallel build that visual_studio.sh wrote into a diagnostic text log beside it, and
# prints each request to build the browser host with its global properties.
set -uo pipefail
export MSYS_NO_PATHCONV=1
vswhere="C:/Program Files (x86)/Microsoft Visual Studio/Installer/vswhere.exe"
msbuild="$("$vswhere" -latest -requires Microsoft.Component.MSBuild -find 'MSBuild\**\Bin\MSBuild.exe' | head -n 1 |
    tr -d '\r')"
logs="$RUNNER_TEMP/visual-studio"
"$msbuild" "$logs/parallel.binlog" -noconlog "-flp:v=diag;logfile=$logs/parallel-diag.log"
ls -la "$logs"
grep -n 'is building .*PalworldRandomizer.Browser.csproj' "$logs/parallel-diag.log" | head -n 40
grep -n 'BC0102' "$logs/parallel-diag.log" | head -n 10
