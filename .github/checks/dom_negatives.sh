# Trial only, for the pull request agent/161-dom-negatives, which never lands. Usage: bash
# .github/checks/dom_negatives.sh <mode>, where the mode is msbuild, dotnet, buildcheck, layers or file-types.
#
# msbuild and dotnet: plant one fault at a time in the renderer PalworldRandomizer.DomRenderer, then build the renderer
# and publish the browser app, with the MSBuild of Visual Studio or with dotnet. Each command writes its own log, must
# exit nonzero and must print the diagnostic the fault calls for. Git resets the tree after each fault. A clean control
# before and after the faults must pass and run the renderer's checks, and a design-time build of a type error must pass
# without running them. msbuild also checks that the lock pins every package, that the compiler is TypeScript 7.0.2 and
# that typescript-eslint loads TypeScript 6.0.3.
# buildcheck: builds the solution of 3.0 at 1ff0141 and of the product head 6330652 in fresh worktrees with the command
# of the parallel build in visual_studio.sh, twice each, and prints what BuildCheck reports as written twice.
# layers: runs the layers rule with a forbidden reference in the renderer, with a solution project in no layer, and
# with the renderer missing from the solution. file-types: commits a JavaScript file in the renderer in a worktree and
# runs the file types check on that commit, after a control on HEAD.
# Exits 1 when a command passes where it must fail, fails where it must pass, or lacks a diagnostic.
set -uo pipefail
export MSYS_NO_PATHCONV=1
mode="$1"
renderer=PalworldRandomizer.DomRenderer
project="$renderer/$renderer.csproj"
browser=PalworldRandomizer.Browser/PalworldRandomizer.Browser.csproj
logs="$RUNNER_TEMP/dom-negatives/$mode"
stamp=".build/Release/$renderer/obj/scripts.checked"
marker="$renderer: compiling and linting"
fixture="$renderer/Fault.ts"
three=1ff014169ff0285db11c06d486aeaf4749d79e02
product=63306524bbfa116626f40fd276dd2688de998a1b
command_path=""
failures=()
mkdir -p "$logs"

# Records a failure and prints it as an error annotation.
fail() {
    echo "::error::$1"
    failures+=("$1")
}

# Finds the MSBuild of Visual Studio.
find_msbuild() {
    local vswhere="C:/Program Files (x86)/Microsoft Visual Studio/Installer/vswhere.exe"
    "$vswhere" -latest -requires Microsoft.Component.MSBuild -find 'MSBuild\**\Bin\MSBuild.exe' | head -n 1 | tr -d '\r'
}

# Builds the renderer in Release with the tool of the mode, with the PATH in command_path when it is set. No MSBuild
# node of an earlier command is reused, since a reused node keeps the environment it started with.
build() {
    if [ "$mode" = msbuild ]; then
        PATH="${command_path:-$PATH}" "$msbuild" "$project" -restore -t:Build -p:Configuration=Release -nologo \
            -v:minimal -nodeReuse:false "$@"
    else
        PATH="${command_path:-$PATH}" dotnet build "$project" -c Release -tl:off -nologo -v:minimal -nodeReuse:false \
            "$@"
    fi
}

# Publishes the browser app in Release with the tool of the mode, with the PATH in command_path when it is set.
publish() {
    if [ "$mode" = msbuild ]; then
        PATH="${command_path:-$PATH}" "$msbuild" "$browser" -restore -t:Publish -p:Configuration=Release -m -nologo \
            -v:minimal -nodeReuse:false
    else
        PATH="${command_path:-$PATH}" dotnet publish "$browser" -c Release -tl:off -nologo -v:minimal -nodeReuse:false
    fi
}

# Builds the renderer as a design-time build of Visual Studio does.
design_time_build() {
    build -p:DesignTimeBuild=true
}

# Fails the case named in the first argument when no line of the log in the second matches the pattern in the third.
expect_line() {
    local line
    line="$(grep -E -m 1 -- "$3" "$2")"

    if [ -n "$line" ]; then
        echo "$1: found: $line"
    else
        fail "$1: no line matches $3"
    fi
}

# Fails the case named in the first argument when a line of the log in the second matches the pattern in the third.
refuse_line() {
    if grep -E -q -- "$3" "$2"; then
        fail "$1: a line matches $3: $(grep -E -m 1 -- "$3" "$2")"
    else
        echo "$1: no line matches $3, as required"
    fi
}

# Runs the command named in the second argument for the case named in the first into its own log, after removing the
# renderer's stamp so that its checks run again. The third argument is pass or fail, and each further argument is a
# pattern that a line of the log must match.
attempt() {
    local name="$1" command="$2" expected="$3" log status pattern
    shift 3
    log="$logs/$(echo "$name" | tr ' ' '-')-$command.log"
    rm -f "$stamp"
    echo "::group::$name: $command"
    "$command" > "$log" 2>&1
    status=$?
    cat "$log"
    echo "::endgroup::"
    echo "$name: $command exited $status"

    if [ "$expected" = pass ] && [ "$status" -ne 0 ]; then
        fail "$name: $command exited $status, not 0"
    elif [ "$expected" = fail ] && [ "$status" -eq 0 ]; then
        fail "$name: $command exited 0, not nonzero"
    fi

    for pattern in "$@"; do
        expect_line "$name: $command" "$log" "$pattern"
    done

    last_log="$log"
}

# Puts the renderer and .editorconfig back as the commit has them, keeping the installed packages.
reset() {
    git checkout -q -- "$renderer" .editorconfig
    git clean -q -f -d -- "$renderer"
}

# Plants a fault with the function in the second argument, then builds and publishes, which must both fail with a line
# matching each pattern after the second argument, and resets the tree. The function true plants nothing, for a fault
# that lies outside the tree.
fault_case() {
    local name="$1" plant="$2"
    shift 2
    "$plant"

    if [ "$plant" != true ]; then
        changed "$name"
    fi

    attempt "$name" build fail "$@"
    attempt "$name" publish fail "$@"
    reset
}

# Builds and publishes the clean tree, which must pass and run the renderer's checks with TypeScript 7.0.2 and ESLint
# 10.17.0.
control_case() {
    attempt "$1" build pass "$marker" "Version 7\.0\.2" "v10\.17\.0"
    refuse_line "$1: build" "$last_log" ": error "
    attempt "$1" publish pass "$marker"
}

# Writes the TypeScript in the first argument to the fault file.
write_fixture() {
    printf '%s' "$1" > "$fixture"
}

# Plants a type error.
plant_type_error() {
    write_fixture $'/** A count that holds text. */\nexport const Count: number = "one";'
}

# Plants an error of the strict preset that compiles.
plant_lint_error() {
    write_fixture $'/** The first of the values. */\nexport function First(values: readonly string[]): string {\n'
    printf '%s' $'    return values[0]!;\n}' >> "$fixture"
}

# Plants a lint warning: an unused disable directive.
plant_lint_warning() {
    write_fixture $'/** The number one. */\n// eslint-disable-next-line no-console\nexport const One = 1;'
}

# Plants trailing spaces, which the [*.ts] section of .editorconfig forbids.
plant_trailing_spaces() {
    write_fixture $'/** The number one. */\nexport const One = 1;   '
}

# Gives the files in Lint/ of the renderer an indent size of 2 in a section of their own.
plant_folder_indent() {
    printf '\n[%s/Lint/*.ts]\nindent_size = 2\n' "$renderer" >> .editorconfig
}

# Removes max_line_length from the [*.ts] section.
plant_missing_key() {
    sed -i '/^\[\*\.ts\]$/,/^$/{/^max_line_length = /d}' .editorconfig
}

# Misspells indent_size in the [*.ts] section.
plant_misspelled_key() {
    sed -i '/^\[\*\.ts\]$/,/^$/s/^indent_size = /indent_sise = /' .editorconfig
}

# Gives TypeScript files the charset latin1, which EditorConfig allows and the lint rules do not support.
plant_unsupported_value() {
    sed -i 's/^\[\*\.ts\]$/[*.ts]\ncharset = latin1/' .editorconfig
}

# Changes the version of jiti in package.json and not in package-lock.json.
plant_stale_lock() {
    sed -i 's/"jiti": "2\.7\.0"/"jiti": "2.6.1"/' "$renderer/package.json"
}

# Changes the first character of the hash of jiti in package-lock.json.
plant_bad_integrity() {
    sed -i 's|"sha512-AC/7JofJvZGrrneWNaEnJeOLUx|"sha512-BC/7JofJvZGrrneWNaEnJeOLUx|' "$renderer/package-lock.json"
}

# Deletes every TypeScript file of the renderer.
plant_no_sources() {
    find "$renderer" -name '*.ts' -not -path "$renderer/node_modules/*" -delete
}

# Checks that the change in the fault really happened, so that a case cannot pass on an unchanged tree.
changed() {
    local untracked
    untracked="$(git ls-files --others --exclude-standard "$renderer")"

    if git diff --quiet -- "$renderer" .editorconfig && [ -z "$untracked" ]; then
        fail "$1: planting the fault changed nothing"
    else
        git status --short -- "$renderer" .editorconfig
    fi
}

# Checks the lock and the installed compilers: exact versions in package.json, a registry URL and a hash for every
# package of the lock, TypeScript 6.0.3 under typescript and 7.0.2 under typescript-7, and TypeScript 6.0.3 in
# typescript-eslint's parser.
check_pins() {
    echo "::group::Lock and compilers"
    (cd "$renderer" && node -e '
const lock = require("./package-lock.json");
const { createRequire } = require("node:module");
const problems = [];
for (const [name, version] of Object.entries(require("./package.json").devDependencies)) {
    if (!/^(npm:[a-z-]+@)?\d+\.\d+\.\d+$/.test(version)) problems.push(`${name} is not pinned: ${version}`);
}
for (const [path, entry] of Object.entries(lock.packages).filter(([path]) => path !== "")) {
    if (!entry.resolved?.startsWith("https://registry.npmjs.org/") || !entry.integrity?.startsWith("sha512-")) {
        problems.push(`${path} has no registry URL or no sha512 hash`);
    }
}
const parser = createRequire(require.resolve("@typescript-eslint/parser"));
const found = {
    "lock typescript": lock.packages["node_modules/typescript"].version,
    "installed typescript": require("./node_modules/typescript/package.json").version,
    "typescript of the parser": parser("typescript").version,
    "lock typescript-7": lock.packages["node_modules/typescript-7"].version,
    "installed typescript-7": require("./node_modules/typescript-7/package.json").version,
};
console.log(JSON.stringify(found, null, 4));
console.log(`typescript of the parser at ${parser.resolve("typescript")}`);
console.log(`${Object.keys(lock.packages).length - 1} packages in the lock`);
for (const [what, version] of Object.entries(found)) {
    if (version !== (what.endsWith("-7") ? "7.0.2" : "6.0.3")) problems.push(`${what} is ${version}`);
}
problems.forEach(problem => console.log(`PROBLEM ${problem}`));
process.exit(problems.length === 0 ? 0 : 1);
') || fail "Lock and compilers: a pin or a version is wrong"
    echo "::endgroup::"
}

# Runs the cases of the TypeScript compiler, the lint rules and the design-time guard.
source_cases() {
    plant_type_error
    attempt "Design-time build of a type error" design_time_build pass
    refuse_line "Design-time build of a type error" "$last_log" "$marker"
    refuse_line "Design-time build of a type error" "$last_log" "TS2322"
    reset
    fault_case "Type error" plant_type_error \
        "Fault\.ts\(2,14\): error TS2322: Type 'string' is not assignable to type 'number'\."
    fault_case "Lint error" plant_lint_error \
        "Fault\.ts\(3,12\): error @typescript-eslint/no-non-null-assertion ?: Forbidden non-null assertion\."
    fault_case "Lint warning" plant_lint_warning \
        "Fault\.ts\(2,1\): [a-z]+.*Unused eslint-disable directive \(no problems were reported from 'no-console'\)" \
        "ESLint found too many warnings \(maximum: 0\)\."
    fault_case "EditorConfig violation" plant_trailing_spaces \
        "Fault\.ts\(2,[0-9]+\): error editorconfig/no-trailing-spaces ?: Trailing spaces not allowed\."
    fault_case "No TypeScript sources" plant_no_sources \
        "error : $renderer has no TypeScript file to compile and lint, not even eslint\.config\.ts\."
}

# Runs the cases of the keys of .editorconfig.
editorconfig_cases() {
    local config_error="Error while loading rule 'editorconfig/[a-z-]+'"
    local indent="EditorConfigRules\.ts\([0-9]+,[0-9]+\): error editorconfig/indent ?: "
    indent+="Expected indentation of 2 spaces but found 4\."
    plant_folder_indent
    changed "Folder-specific key"
    attempt "Folder-specific key" build fail "$indent"
    refuse_line "Folder-specific key: build" "$last_log" "eslint\.config\.ts\([0-9]+,[0-9]+\): error"
    attempt "Folder-specific key" publish fail "$indent"
    reset
    fault_case "Missing key" plant_missing_key "$config_error" \
        "\.editorconfig gives .* no value for max_line_length, which a lint rule reads"
    fault_case "Misspelled key" plant_misspelled_key "$config_error" \
        "\.editorconfig gives .* the keys indent_sise, which no lint rule reads"
    fault_case "Unsupported value" plant_unsupported_value "$config_error" \
        "\.editorconfig gives .* charset = latin1, not one of utf-8, utf-8-bom"
}

# Runs the cases of the lock and of Node.js missing from the PATH.
install_cases() {
    local missing_node="error : $renderer compiles and lints its TypeScript with Node\.js and npm, and found them "
    missing_node+="missing from the PATH\. Install Node\.js 22\.13 or later, which comes with npm, from "
    missing_node+="https://nodejs\.org/, then restart Visual Studio or the command prompt and build again\."
    fault_case "Stale lock" plant_stale_lock \
        "can only install packages when your package\.json and package-lock\.json or npm-shrinkwrap\.json are in sync"
    fault_case "Bad integrity" plant_bad_integrity "EINTEGRITY"
    command_path="$(echo "$PATH" | tr ':' '\n' | grep -v -i -E 'node|npm' | paste -s -d ':')"
    hash -r

    if PATH="$command_path" command -v node || PATH="$command_path" command -v npm \
        || PATH="$command_path" cmd.exe /c "where node"; then
        fail "Node absent: node or npm is still on the stripped PATH"
    fi

    echo "Node absent: dotnet stays at $(PATH="$command_path" command -v dotnet)"
    fault_case "Node absent" true "$missing_node"
    command_path=""
}

# Runs every renderer case with the tool of the mode, between two controls.
renderer_cases() {
    if [ "$mode" = msbuild ]; then
        msbuild="$(find_msbuild)"
        echo "MSBuild: $msbuild"
    fi

    control_case "Control before the faults"

    if [ "$mode" = msbuild ]; then
        check_pins
    fi

    source_cases
    editorconfig_cases
    install_cases
    control_case "Control after the faults"
}

# Builds the solution in Release with the MSBuild of Visual Studio in parallel, with BuildCheck, in the worktree in the
# first argument, into the log in the second, and prints what BuildCheck reported as written twice or shared.
buildcheck_build() {
    echo "::group::$2"
    (cd "$1" && "$msbuild" PalworldRandomizer.slnx -restore -t:Build -p:Configuration=Release -m -nologo -v:minimal \
        -check) > "$logs/$2.log" 2>&1
    local status=$?
    cat "$logs/$2.log"
    echo "::endgroup::"
    echo "$2: exited $status"

    if [ "$status" -ne 0 ]; then
        fail "$2: exited $status"
    fi

    echo "$2: $(grep -c -E 'BC0101|BC0102' "$logs/$2.log") lines of BC0101 or BC0102, distinct:"
    grep -o -E 'warning BC010[12]: .*' "$logs/$2.log" | sed 's/ \[[^]]*\]$//' | sort | uniq -c
}

# Builds 3.0 and the product head in fresh worktrees, clean and then again.
buildcheck_cases() {
    msbuild="$(find_msbuild)"
    local label sha

    for label in 3.0 product; do
        sha="$three"

        if [ "$label" = product ]; then
            sha="$product"
        fi

        git fetch -q --no-tags --depth 1 origin "$sha" || fail "BuildCheck: cannot fetch $sha"
        git worktree add -q --detach "$RUNNER_TEMP/buildcheck-$label" "$sha" || fail "BuildCheck: no worktree of $sha"
        echo "BuildCheck on $label: $(git -C "$RUNNER_TEMP/buildcheck-$label" rev-parse HEAD)"
        buildcheck_build "$RUNNER_TEMP/buildcheck-$label" "BuildCheck-$label-clean"
        buildcheck_build "$RUNNER_TEMP/buildcheck-$label" "BuildCheck-$label-again"
    done
}

# Runs the layers rule for the case named in the first argument into its own log. The second argument is pass or
# fail, the third names a command that prints what the case needs to show, and each further argument is a pattern
# that a line of the log must match.
layers_attempt() {
    local name="$1" expected="$2" show="$3" log status pattern
    shift 3
    log="$logs/$(echo "$name" | tr ' ' '-').log"
    echo "::group::$name"
    bash .github/checks/csharp_rules.sh layers > "$log" 2>&1
    status=$?
    cat "$log"
    echo "::endgroup::"
    echo "$name: the layers rule exited $status"

    if [ "$expected" = fail ] && [ "$status" -eq 0 ]; then
        fail "$name: the layers rule exited 0, not nonzero"
    elif [ "$expected" = pass ] && [ "$status" -ne 0 ]; then
        fail "$name: the layers rule exited $status, not 0"
    fi

    for pattern in "$@"; do
        expect_line "$name" "$log" "$pattern"
    done

    "$show"
    git checkout -q -- "$project" PalworldRandomizer.slnx
}

# Prints the project references of the renderer and of the browser UI as csharp_projects.sh described them and as their
# restores wrote them into their assets files.
print_references() {
    python3 - "$RUNNER_TEMP/csharp-rules/projects" <<'EOF'
import json, os, sys
folder = sys.argv[1]
for name, path in [("renderer", f"{folder}/scripts/PalworldRandomizer.DomRenderer.json"),
        ("browser UI", f"{folder}/PalworldRandomizer.Browser.json")]:
    described = json.load(open(path))
    items = [(item["Identity"], item.get("ReferenceOutputAssembly"))
        for item in described["Items"].get("ProjectReference", [])]
    print(f"{name}: ProjectReference items with ReferenceOutputAssembly: {items}")
    assets = json.load(open(described["Properties"]["ProjectAssetsFile"]))
    frameworks = assets["project"]["restore"]["frameworks"].values()
    print(f"{name}: projectReferences in the assets: {[list(f['projectReferences']) for f in frameworks]}")
EOF
}

# Adds the item in the first argument to the renderer's project file in an item group of its own.
add_renderer_item() {
    sed -i '/^<\/Project>$/d' "$project"
    printf '    <ItemGroup>\n        %s\n    </ItemGroup>\n\n</Project>\n' "$1" >> "$project"
    git diff -- "$project"
}

# Runs the layers rule on forbidden references, a solution project in no layer and a solution without the renderer.
layers_cases() {
    local core='..\PalworldRandomizer.Core\PalworldRandomizer.Core.csproj'
    add_renderer_item "<ProjectReference Include=\"$core\" />"
    layers_attempt "Forbidden reference" fail print_references \
        "$renderer/$renderer\.csproj: a reference to PalworldRandomizer\.Core in a project without C#"
    add_renderer_item "<ProjectReference Include=\"$core\" ReferenceOutputAssembly=\"true\" />"
    layers_attempt "Forbidden reference with its output assembly" fail print_references \
        "$renderer/$renderer\.csproj: a reference to PalworldRandomizer\.Core in a project without C#"
    add_renderer_item '<PackageReference Include="Avalonia" />'
    layers_attempt "Forbidden package" fail true \
        "$renderer/$renderer\.csproj: a reference to Avalonia in a project without C#"
    sed -i 's|^</Solution>$|    <Project Path=".github\\checks\\shell-tests\\ShellTests.csproj" />\n</Solution>|' \
        PalworldRandomizer.slnx
    git diff -- PalworldRandomizer.slnx
    layers_attempt "Solution project in no layer" fail true \
        "PalworldRandomizer\.slnx: the project ShellTests, in no layer and not a project without C#"
    sed -i "/$renderer\\.csproj/d" PalworldRandomizer.slnx
    git diff -- PalworldRandomizer.slnx
    layers_attempt "Renderer missing from the solution" fail true "PalworldRandomizer\.slnx: .*$renderer"
}

# Runs the file types check on HEAD and on a commit that adds a JavaScript file to the renderer, in a worktree.
file_types_cases() {
    local tree="$RUNNER_TEMP/file-types" status
    git worktree add -q --detach "$tree" HEAD || fail "File types: no worktree"
    (cd "$tree" && python .github/checks/file_types.py) > "$logs/control.log" 2>&1
    status=$?
    cat "$logs/control.log"
    echo "Control: exited $status"

    if [ "$status" -ne 0 ]; then
        fail "File types control: exited $status"
    fi

    printf 'export const one = 1;\n' > "$tree/$renderer/Fault.js"
    git -C "$tree" add "$renderer/Fault.js"
    git -C "$tree" -c user.name=trial -c user.email=trial@example.invalid commit -q -m "Track a JavaScript file"
    (cd "$tree" && python .github/checks/file_types.py) > "$logs/javascript.log" 2>&1
    status=$?
    cat "$logs/javascript.log"
    echo "Tracked JavaScript: exited $status"

    if [ "$status" -eq 0 ]; then
        fail "Tracked JavaScript: the file types check exited 0, not nonzero"
    fi

    expect_line "Tracked JavaScript" "$logs/javascript.log" \
        "::error::1 JavaScript files in $renderer/, which compiles its JavaScript from TypeScript"
    expect_line "Tracked JavaScript" "$logs/javascript.log" "^$renderer/Fault\.js$"
}

case "$mode" in
    msbuild | dotnet)
        renderer_cases
        ;;
    buildcheck)
        buildcheck_cases
        ;;
    layers)
        layers_cases
        ;;
    file-types)
        file_types_cases
        ;;
    *)
        fail "Unknown mode $mode"
        ;;
esac

if [ "${#failures[@]}" -gt 0 ]; then
    echo "::error::${#failures[@]} failed expectations of the $mode cases"
    printf '%s\n' "${failures[@]}"
    exit 1
fi

echo "Every $mode case failed or passed as it must, with the diagnostics it must print."
