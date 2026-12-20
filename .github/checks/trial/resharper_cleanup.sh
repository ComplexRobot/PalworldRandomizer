# Runs ReSharper's Reformat Code profile on the C# files, reports what it changed and whether dotnet format
# whitespace accepts the result.
set -uo pipefail
solution=PalworldRandomizer.slnx
start=$(date +%s)
if ! jb cleanupcode "$solution" --profile="Built-in: Reformat Code" --include="**/*.cs" --verbosity=WARN --properties:TreatWarningsAsErrors=false; then
    echo "::warning::jb cleanupcode failed on the slnx; retrying with a generated sln."
    dotnet new sln -n Trial --format sln
    dotnet sln Trial.sln add $(git ls-files '*.csproj' | grep -v '^.github')
    solution=Trial.sln
    jb cleanupcode "$solution" --profile="Built-in: Reformat Code" --include="**/*.cs" --verbosity=WARN --properties:TreatWarningsAsErrors=false || exit 1
    rm -f Trial.sln
fi
echo "cleanupcode seconds: $(( $(date +%s) - start ))"
echo "=== diff stat ==="
git diff --stat -- '*.cs'
echo "=== numstat totals ==="
git diff --numstat -- '*.cs' | awk '{a+=$1; d+=$2; f++} END {print f" files, +"a" -"d}'
echo "=== full diff ==="
git diff -- '*.cs' | tee "$RUNNER_TEMP/resharper.diff"
git diff --exit-code --quiet -- '*.cs'
echo "::notice::git diff --exit-code after cleanupcode: $?"
git -c user.name=trial -c user.email=trial@example.com commit -qam "ReSharper output" || true
start=$(date +%s)
dotnet format whitespace . --folder --verify-no-changes --verbosity diagnostic
echo "::notice::dotnet format whitespace --verify-no-changes on ReSharper output: $?"
echo "whitespace seconds: $(( $(date +%s) - start ))"
bash .github/checks/format.sh
echo "::notice::format.sh on ReSharper output: $?"
