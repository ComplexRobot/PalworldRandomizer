# Trial only, never to land. Builds the csharp-rules tool as agent/161-rules-tool-settings (#248) has it at 41fbc24:
# its project file, its entry point and its other sources, with the four new rule files of this branch added as they
# are, under the repo's committed settings and with that branch's build command. Prints the fetched commit and fails
# unless it is the pinned one, then the build's output, the lines of it that name each of the four files and the
# number of lines naming any other file, and exits with the build's status.
set -euo pipefail
tool=41fbc244fc93e8137f1f8f7688cb3cd6048010e1
folder=.github/checks/csharp-rules
new=(EditorConfigSettings.cs Qualification.cs UsingDirectives.cs OperatorPlacement.cs)
git fetch --no-tags --depth=1 origin "$tool"
echo "Pinned commit: $tool"
echo "Fetched commit: $(git rev-parse FETCH_HEAD)"
[ "$(git rev-parse FETCH_HEAD)" = "$tool" ]
git checkout "$tool" -- "$folder"
echo "Program.cs blob at the pinned commit: $(git rev-parse "$tool:$folder/Program.cs")"
echo "Program.cs blob in the working tree: $(git hash-object "$folder/Program.cs")"
git diff --quiet "$tool" -- "$folder/Program.cs" "$folder/CSharpRules.csproj"
echo "Files of $folder that now differ from the checked-out commit:"
git status --short -- "$folder"

for file in "${new[@]}"; do
    git diff --quiet HEAD -- "$folder/$file"
    echo "$folder/$file is as this branch has it."
done

work="$RUNNER_TEMP/csharp-rules"
status=0
dotnet build .github/checks/csharp-rules/CSharpRules.csproj -c Release -v:quiet -nologo -tl:off -o "$work/bin" \
    > "$RUNNER_TEMP/build.txt" 2>&1 || status=$?
cat "$RUNNER_TEMP/build.txt"

for file in "${new[@]}"; do
    echo "Lines naming $file: $(grep -c "csharp-rules/$file(" "$RUNNER_TEMP/build.txt" || true)"
    grep "csharp-rules/$file(" "$RUNNER_TEMP/build.txt" || true
done

pattern="csharp-rules/($(IFS='|'; echo "${new[*]}"))\("
echo "Diagnostic lines naming another file: $(grep -E ': (error|warning) ' "$RUNNER_TEMP/build.txt" \
    | grep -c -v -E "$pattern" || true)"
echo "Build exit status: $status"
exit "$status"
