# Usage: bash .github/checks/visual_studio.sh, on a Windows runner with Visual Studio, after the WebAssembly build
# tools are installed. Builds the solution with Visual Studio itself (devenv.com) and publishes the browser app with
# the MSBuild of Visual Studio, the way the Publish command of Visual Studio runs it. Checks the TypeScript renderer
# PalworldRandomizer.DomRenderer and its browser scripts in Browser/ along the way: a clean build from a checkout
# without node_modules, .build and .publish, an incremental build that leaves the renderer alone, a new, an edited, a
# renamed and a deleted renderer file, a clean and an incremental publish, a publish after adding, renaming and
# deleting a renderer file and after adding and deleting a browser script in a folder of its own under Browser/ with
# its own tsconfig.json, and a parallel MSBuild build of the solution with BuildCheck. After each step the renderer
# output folder must hold one JavaScript file for each renderer module, the TypeScript files outside Browser/, Lint/,
# WireTests/ and RendererTests/ but eslint.config.ts, the browser script folder of the renderer's output must hold one
# JavaScript file for each file under Browser/ but the .d.ts files, neither with a stale file, and the renderer must
# have checked and compiled its files exactly as often as the step needs. After each publish the folder renderer/ of
# the published wwwroot must hold the same files as the renderer output folder and the renderer's style sheets in
# Styles/, the root of the published wwwroot the same JavaScript files as the browser script folder and no other file
# named after one, and the publication no TypeScript file. Visual Studio's design-time builds leave the renderer alone,
# so only the build itself runs it. Runs every step even after a failure, prints each failure and exits 1 when there
# was one.
set -uo pipefail
export MSYS_NO_PATHCONV=1
renderer=PalworldRandomizer.DomRenderer
output=".build/Release/$renderer/wwwroot"
browser_output=".build/Release/$renderer/browser"
publication=".publish/Browser"
published="$publication/wwwroot/renderer"
marker="$renderer: compiling and linting"
browser_published="$publication/wwwroot"
probe="$renderer/BuildProbe.ts"
renamed="$renderer/BuildProbeRenamed.ts"
browser_probe_folder="$renderer/Browser/BuildProbe"
browser_probe="$browser_probe_folder/build-probe.ts"
avalonia_script="avalonia-sw.js"
logs="$RUNNER_TEMP/visual-studio"
vswhere="C:/Program Files (x86)/Microsoft Visual Studio/Installer/vswhere.exe"
devenv="$("$vswhere" -latest -property productPath | tr -d '\r')"
devenv="${devenv%.exe}.com"
msbuild="$("$vswhere" -latest -requires Microsoft.Component.MSBuild -find 'MSBuild\**\Bin\MSBuild.exe' | head -n 1 |
    tr -d '\r')"
failures=()
mkdir -p "$logs"
echo "Visual Studio: $devenv"
echo "MSBuild: $msbuild"
"$msbuild" -version -nologo
node --version
npm --version

# Writes a TypeScript module to the path in the first argument whose one constant holds the text in the second.
write_module() {
    printf '/** The text of the build probe. */\nexport const BuildProbe = "%s";' "$2" > "$1"
}

# Prints the renderer modules as the JavaScript files that the build makes of them, one relative path a line, sorted.
renderer_scripts() {
    (cd "$renderer" && find . -name '*.ts' -not -path './node_modules/*' -not -path './Browser/*' \
        -not -path './Lint/*' -not -path './WireTests/*' -not -path './RendererTests/*' -not -name '*.d.ts' \
        -not -name eslint.config.ts |
        sed 's|^\./||; s|\.ts$|.js|' | sort)
}

# Prints the renderer's style sheets, the CSS files under Styles/, one relative path a line, sorted.
renderer_styles() {
    (cd "$renderer" && find Styles -name '*.css' | sort)
}

# Prints the browser scripts as the JavaScript files that the build makes of them, one file name a line, sorted.
browser_scripts() {
    (cd "$renderer/Browser" && find . -name '*.ts' -not -name '*.d.ts' | sed 's|^.*/||; s|\.ts$|.js|' | sort)
}

# Prints the files below the folder in the first argument, one relative path a line, sorted, and nothing when that
# folder does not exist.
files_below() {
    (cd "$1" 2> /dev/null && find . -type f | sed 's|^\./||' | sort) || true
}

# Prints the JavaScript files at the root of the published wwwroot and the files named after them, such as compressed
# copies, one file name a line, sorted, without those of the script that Avalonia.Browser publishes there.
published_root_scripts() {
    (cd "$browser_published" 2> /dev/null && find . -maxdepth 1 -type f \( -name '*.js' -o -name '*.js.*' \) \
        -not -name "$avalonia_script*" | sed 's|^\./||' | sort) || true
}

# Fails the step named in the first argument when the files listed in the third argument, which the folder in the
# second holds, differ from those listed in the fourth.
compare_files() {
    if [ "$3" != "$4" ]; then
        fail "$1: $2 holds [${3//$'\n'/ }], not [${4//$'\n'/ }]"
    fi
}

# Records a failure and prints it as an error annotation.
fail() {
    echo "::error::$1"
    failures+=("$1")
}

# Runs the command after the first two arguments, the step's name and the number of times the renderer must check and
# compile its files, into the step's log. Fails the step when the command fails or the count differs, then compares
# the renderer output folder and the browser script folder with the renderer's TypeScript files.
step() {
    local name="$1" runs="$2" log
    shift 2
    log="$logs/$(echo "$name" | tr ' ' '-').log"
    echo "::group::$name"
    "$@" 2>&1 | tee "$log"
    local status="${PIPESTATUS[0]}"
    echo "::endgroup::"

    if [ "$status" -ne 0 ]; then
        fail "$name: exited $status"
    fi

    local counted
    counted="$(grep -c "$marker" "$log")"

    if [ "$counted" -ne "$runs" ]; then
        fail "$name: the renderer checked and compiled its files $counted times, not $runs"
    fi

    compare_files "$name" "$output" "$(files_below "$output")" "$(renderer_scripts)"
    compare_files "$name" "$browser_output" "$(files_below "$browser_output")" "$(browser_scripts)"
}

# Runs a publish step with the arguments of step, then compares the published renderer folder and the scripts at the
# root of the published wwwroot as well, and fails when the publication holds a TypeScript file.
publish_step() {
    step "$@"
    compare_files "$1" "$published" "$(files_below "$published")" "$( (renderer_scripts; renderer_styles) | sort)"
    compare_files "$1" "the root of $browser_published" "$(published_root_scripts)" "$(browser_scripts)"
    local typescript
    typescript="$(cd "$publication" && find . -type f -name '*.ts' | sort)"

    if [ -n "$typescript" ]; then
        fail "$1: $publication holds the TypeScript files [${typescript//$'\n'/ }]"
    fi
}

# Builds the solution in Release with Visual Studio.
visual_studio_build() {
    "$devenv" PalworldRandomizer.slnx /Build "Release|Any CPU"
}

# Publishes the browser app in Release with the MSBuild of Visual Studio.
visual_studio_publish() {
    "$msbuild" PalworldRandomizer.Browser/PalworldRandomizer.Browser.csproj -restore -t:Publish \
        -p:Configuration=Release -m -nologo -v:minimal
}

# Builds the solution in Release with the MSBuild of Visual Studio in parallel, with BuildCheck. Prints each shared
# output path and each file written twice that BuildCheck reports, and fails when one of them is the renderer's.
parallel_build() {
    "$msbuild" PalworldRandomizer.slnx -restore -t:Build -p:Configuration=Release -m -nologo -v:minimal -check |
        tee "$logs/parallel-checks.log"
    local status="${PIPESTATUS[0]}"
    echo "Shared output paths and files written twice that BuildCheck reported:"
    grep -E 'BC0101|BC0102' "$logs/parallel-checks.log" | sort -u

    if grep -E 'BC0101|BC0102' "$logs/parallel-checks.log" | grep -q "$renderer"; then
        return 1
    fi

    return "$status"
}

rm -rf .build .publish "$renderer/node_modules"
step "Clean build" 1 visual_studio_build
step "Incremental build" 0 visual_studio_build
write_module "$probe" first
step "Build after adding a file" 1 visual_studio_build

if ! grep -q '"first"' "$output/BuildProbe.js" 2> /dev/null; then
    fail "Build after adding a file: $output/BuildProbe.js does not hold the new text"
fi

write_module "$probe" second
step "Build after editing a file" 1 visual_studio_build

if ! grep -q '"second"' "$output/BuildProbe.js" 2> /dev/null; then
    fail "Build after editing a file: $output/BuildProbe.js does not hold the edited text"
fi

mv "$probe" "$renamed"
step "Build after renaming a file" 1 visual_studio_build
rm "$renamed"
step "Build after deleting a file" 1 visual_studio_build
rm -rf .publish
publish_step "Clean publish" 0 visual_studio_publish

if [ ! -f "$browser_published/index.html" ]; then
    fail "Clean publish: no $browser_published/index.html"
fi

publish_step "Incremental publish" 0 visual_studio_publish
write_module "$probe" publish
publish_step "Publish after adding a file" 1 visual_studio_publish

if ! grep -q '"publish"' "$published/BuildProbe.js" 2> /dev/null; then
    fail "Publish after adding a file: $published/BuildProbe.js does not hold the new text"
fi

mv "$probe" "$renamed"
publish_step "Publish after renaming a file" 1 visual_studio_publish
rm "$renamed"
publish_step "Publish after deleting a file" 1 visual_studio_publish
mkdir "$browser_probe_folder"
printf '{ "extends": "../tsconfig.json", "compilerOptions": { "rootDir": "." }, "include": ["*.ts"] }' \
    > "$browser_probe_folder/tsconfig.json"
write_module "$browser_probe" browser
publish_step "Publish after adding a browser script" 1 visual_studio_publish

if ! grep -q '"browser"' "$browser_published/build-probe.js" 2> /dev/null; then
    fail "Publish after adding a browser script: $browser_published/build-probe.js does not hold the new text"
fi

rm -r "$browser_probe_folder"
publish_step "Publish after deleting a browser script" 1 visual_studio_publish
step "Parallel build" 0 parallel_build
untracked="$(git status --porcelain)"

if [ -n "$untracked" ]; then
    fail "The builds left changes or files that Git tracks or shows: ${untracked//$'\n'/ }"
fi

if [ "${#failures[@]}" -gt 0 ]; then
    echo "::error::${#failures[@]} failed checks of the Visual Studio build and publish"
    printf '%s\n' "${failures[@]}"
    exit 1
fi

echo "Visual Studio built and published the solution, and the renderer output and the browser scripts matched their" \
    "TypeScript files each time."
