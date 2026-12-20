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
source .github/checks/csharp_project_list.sh
cases_folder="$RUNNER_TEMP/layers-cases"
checked="the rule layers"
source .github/checks/cases.sh
planted=("$renderer" "$core" "$solution")
check_command=(bash .github/checks/csharp_rules.sh layers)
core_reference='..\PalworldRandomizer.Core\PalworldRandomizer.Core.csproj'
renderer_reference='..\PalworldRandomizer.DomRenderer\PalworldRandomizer.DomRenderer.csproj'
browser_references="PalworldRandomizer.Browser refers to the projects PalworldRandomizer.DomRenderer, "
browser_references+="PalworldRandomizer.Presentation."
renderer_to_core="$renderer: a reference to PalworldRandomizer.Core in a project without C#"

# Adds the item in the second argument to the project file in the first, in an item group of its own at its end.
add_item() {
    sed -i '/^<\/Project>$/d' "$1"
    printf '    <ItemGroup>\n        %s\n    </ItemGroup>\n\n</Project>\n' "$2" >> "$1"
}

# Runs the case named in the first argument, planted alone in a tracked project or solution file, as
# run_planted_case runs it, with the other arguments.
run_case() {
    run_planted_case "$1" "$2" planted "${@:3}"
}

run_planted_case "Clean tree" pass clean "$browser_references"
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

end_cases "cases of the rule layers" \
    "Every case of the rule layers passed or failed as it must, with each of its lines once."
