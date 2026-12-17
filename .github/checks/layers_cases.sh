# Usage: bash .github/checks/layers_cases.sh, in the Layers job after the WebAssembly build tools are installed and the
# tracked text files are listed. Runs the rule layers on the clean tree and once for each case below, each planted alone
# in a tracked project or solution file and undone with git before the next, and keeps each run's log apart. A case
# that must pass exits 0, and a case that must fail exits nonzero, and each prints each of its lines exactly once:
# - the clean tree passes and the browser UI refers to the renderer and presentation;
# - the renderer refers to the core with ReferenceOutputAssembly left out, which its SDK sets to false;
# - the renderer refers to the core with ReferenceOutputAssembly true, which its assets file also holds;
# - the core refers to the renderer with ReferenceOutputAssembly false;
# - the renderer refers to a package;
# - the solution file leaves out the renderer;
# - the solution file names a test project;
# - the solution file names the core's project file with forward slashes, which passes.
# Prints each run's log and each case that did not end as it must, and exits 1 when there was one.
set -uo pipefail
logs="$RUNNER_TEMP/layers-cases"
renderer=PalworldRandomizer.DomRenderer/PalworldRandomizer.DomRenderer.csproj
core=PalworldRandomizer.Core/PalworldRandomizer.Core.csproj
solution=PalworldRandomizer.slnx
planted=("$renderer" "$core" "$solution")
core_reference='..\PalworldRandomizer.Core\PalworldRandomizer.Core.csproj'
renderer_reference='..\PalworldRandomizer.DomRenderer\PalworldRandomizer.DomRenderer.csproj'
clean="Clean tree"
browser_references="PalworldRandomizer.Browser refers to the projects PalworldRandomizer.DomRenderer, "
browser_references+="PalworldRandomizer.Presentation."
renderer_to_core="$renderer: a reference to PalworldRandomizer.Core in a project without C#"
failures=()
mkdir -p "$logs"

# Records a failure and prints it as an error annotation.
fail() {
    echo "::error::$1"
    failures+=("$1")
}

# Adds the item in the second argument to the project file in the first, in an item group of its own at its end.
add_item() {
    sed -i '/^<\/Project>$/d' "$1"
    printf '    <ItemGroup>\n        %s\n    </ItemGroup>\n\n</Project>\n' "$2" >> "$1"
}

# Runs the rule layers for the case named in the first argument into the case's own log and then undoes the planted
# change. The second argument is pass or fail, and each further argument is a line that the log must hold exactly once.
# Fails a case other than the clean tree when nothing was planted.
run_case() {
    local name="$1" expected="$2" log status line count
    shift 2
    log="$logs/$(echo "$name" | tr ' ' '-').log"

    if [ "$name" != "$clean" ] && git diff --quiet -- "${planted[@]}"; then
        fail "$name: planting the case changed nothing"
    fi

    git diff -- "${planted[@]}"
    echo "::group::$name"
    bash .github/checks/csharp_rules.sh layers > "$log" 2>&1
    status=$?
    cat "$log"
    echo "::endgroup::"
    git checkout -q -- "${planted[@]}"
    echo "$name: the rule layers exited $status"

    if [ "$expected" = pass ] && [ "$status" -ne 0 ]; then
        fail "$name: the rule layers exited $status, not 0"
    elif [ "$expected" = fail ] && [ "$status" -eq 0 ]; then
        fail "$name: the rule layers exited 0, not nonzero"
    fi

    for line in "$@"; do
        count="$(grep -c -F -x -- "$line" "$log")"

        if [ "$count" -ne 1 ]; then
            fail "$name: $count lines read \"$line\", not 1"
        fi
    done
}

run_case "$clean" pass "$browser_references"
add_item "$renderer" "<ProjectReference Include=\"$core_reference\" />"
run_case "Renderer to the core" fail "$renderer_to_core"
add_item "$renderer" "<ProjectReference Include=\"$core_reference\" ReferenceOutputAssembly=\"true\" />"
run_case "Renderer to the core with its output assembly" fail "$renderer_to_core"
add_item "$core" "<ProjectReference Include=\"$renderer_reference\" ReferenceOutputAssembly=\"false\" />"
run_case "Core to the renderer without its output assembly" fail \
    "$core: a reference to the project PalworldRandomizer.DomRenderer, off the list of PalworldRandomizer.Core"
add_item "$renderer" '<PackageReference Include="Avalonia" />'
run_case "Renderer to a package" fail "$renderer: a reference to Avalonia in a project without C#"
sed -i '/PalworldRandomizer\.DomRenderer\.csproj/d' "$solution"
run_case "Solution without the renderer" fail "$solution: no entry for $renderer, a project of the layers or without C#"
sed -i 's|^</Solution>$|    <Project Path=".github\\checks\\shell-tests\\ShellTests.csproj" />\n</Solution>|' \
    "$solution"
run_case "Solution with a test project" fail \
    "$solution: the project .github/checks/shell-tests/ShellTests.csproj, in no layer and not a project without C#"
sed -i 's|Core\\PalworldRandomizer\.Core\.csproj"|Core/PalworldRandomizer.Core.csproj"|' "$solution"
run_case "Solution with forward slashes" pass "$browser_references"

if [ "${#failures[@]}" -gt 0 ]; then
    echo "::error::${#failures[@]} cases of the rule layers did not end as they must"
    printf '%s\n' "${failures[@]}"
    exit 1
fi

echo "Every case of the rule layers passed or failed as it must, with each of its lines once."
