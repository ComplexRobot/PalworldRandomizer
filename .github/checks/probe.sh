# Probe of BuildCheck BC0202: does a read of an unset property in an imported file of one project count against a
# later project that sets that property in its project file? Builds A then B in one MSBuild run, then B alone, then B
# then A, with the MSBuild of Visual Studio, and prints each output.
set -uo pipefail
export MSYS_NO_PATHCONV=1
vswhere="C:/Program Files (x86)/Microsoft Visual Studio/Installer/vswhere.exe"
msbuild="$("$vswhere" -latest -requires Microsoft.Component.MSBuild -find 'MSBuild\**\Bin\MSBuild.exe' | head -n 1 |
    tr -d '\r')"
work="$RUNNER_TEMP/visual-studio/bc0202-probe"
mkdir -p "$work"
cd "$work"
printf '%s\n' '<Project>' \
    '    <Target Name="Build" Condition=" '"'"'$(Probe)'"'"' != '"'"'never'"'"' ">' \
    '        <Message Importance="high" Text="$(MSBuildProjectName) read Probe as [$(Probe)]" />' \
    '    </Target>' '</Project>' > common.targets
printf '%s\n' '<Project>' '    <Import Project="common.targets" />' '</Project>' > A.proj
printf '%s\n' '<Project>' '    <PropertyGroup>' '        <Probe>set</Probe>' '    </PropertyGroup>' \
    '    <Import Project="common.targets" />' '</Project>' > B.proj
printf '%s\n' '<Project>' '    <Target Name="Build">' \
    '        <MSBuild Projects="A.proj;B.proj" BuildInParallel="false" />' '    </Target>' '</Project>' > a-then-b.proj
printf '%s\n' '<Project>' '    <Target Name="Build">' \
    '        <MSBuild Projects="B.proj;A.proj" BuildInParallel="false" />' '    </Target>' '</Project>' > b-then-a.proj
head -n 50 common.targets A.proj B.proj a-then-b.proj
"$msbuild" -version -nologo

for entry in a-then-b.proj B.proj b-then-a.proj; do
    echo "::group::$entry"
    "$msbuild" "$entry" -check -m:1 -nologo -v:normal 2>&1 | tee "$entry.log"
    echo "::endgroup::"
    echo "$entry: BC0202 lines:"
    grep 'BC0202' "$entry.log" | sort -u || true
done
