# Usage: bash .github/checks/visual_studio.sh, on a Windows runner with Visual Studio, after the WebAssembly build
# tools are installed. Builds the solution with Visual Studio itself (devenv.com) and publishes the browser app with
# the MSBuild of Visual Studio, the way the Publish command of Visual Studio runs it. Checks the TypeScript renderer
# PalworldRandomizer.DomRenderer along the way: a clean build from a checkout without node_modules, .build and
# .publish, an incremental build that leaves the renderer alone, a new, an edited, a renamed and a deleted TypeScript
# file, a clean and an incremental publish, and a parallel MSBuild build of the solution with BuildCheck. After each
# step the renderer output folder must hold one JavaScript file for each TypeScript file of the renderer, with no stale
# file, and the renderer must have checked and compiled its files exactly as often as the step needs. Visual Studio's
# design-time builds leave the renderer alone, so only the build itself runs it. Runs every step even after a failure,
# prints each failure and exits 1 when there was one.
set -uo pipefail
export MSYS_NO_PATHCONV=1
renderer=PalworldRandomizer.DomRenderer
output=".build/Release/$renderer/wwwroot"
marker="$renderer: compiling and linting"
probe="$renderer/BuildProbe.ts"
renamed="$renderer/BuildProbeRenamed.ts"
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

# Records a failure and prints it as an error annotation.
fail() {
    echo "::error::$1"
    failures+=("$1")
}

# Runs the command after the first two arguments, the step's name and the number of times the renderer must check and
# compile its files, into the step's log. Fails the step when the command fails or the count differs, then compares
# the renderer output folder with the renderer's TypeScript files.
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

    local expected found
    expected="$(cd "$renderer" && find . -name '*.ts' -not -path './node_modules/*' -not -name '*.d.ts' \
        -not -name eslint.config.ts | sed 's|^\./||; s|\.ts$|.js|' | sort)"
    found="$( (cd "$output" 2> /dev/null && find . -type f | sed 's|^\./||' | sort) || true)"

    if [ "$expected" != "$found" ]; then
        fail "$name: $output holds [${found//$'\n'/ }], not [${expected//$'\n'/ }]"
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
printf 'export const buildProbe = "first";' > "$probe"
step "Build after adding a file" 1 visual_studio_build

if ! grep -q '"first"' "$output/BuildProbe.js" 2> /dev/null; then
    fail "Build after adding a file: $output/BuildProbe.js does not hold the new text"
fi

printf 'export const buildProbe = "second";' > "$probe"
step "Build after editing a file" 1 visual_studio_build

if ! grep -q '"second"' "$output/BuildProbe.js" 2> /dev/null; then
    fail "Build after editing a file: $output/BuildProbe.js does not hold the edited text"
fi

mv "$probe" "$renamed"
step "Build after renaming a file" 1 visual_studio_build
rm "$renamed"
step "Build after deleting a file" 1 visual_studio_build
rm -rf .publish
step "Clean publish" 0 visual_studio_publish

if [ ! -f .publish/Browser/wwwroot/index.html ]; then
    fail "Clean publish: no .publish/Browser/wwwroot/index.html"
fi

step "Incremental publish" 0 visual_studio_publish
printf 'export const buildProbe = "publish";' > "$probe"
step "Publish after adding a file" 1 visual_studio_publish
rm "$probe"
step "Parallel build" 1 parallel_build
untracked="$(git status --porcelain)"

if [ -n "$untracked" ]; then
    fail "The builds left changes or files that Git tracks or shows: ${untracked//$'\n'/ }"
fi

if [ "${#failures[@]}" -gt 0 ]; then
    echo "::error::${#failures[@]} failed checks of the Visual Studio build and publish"
    printf '%s\n' "${failures[@]}"
    exit 1
fi

echo "Visual Studio built and published the solution, and the renderer output matched its TypeScript files each time."
