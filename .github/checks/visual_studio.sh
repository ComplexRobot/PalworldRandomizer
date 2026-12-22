# Usage: bash .github/checks/visual_studio.sh, on a Windows runner with Visual Studio, after the WebAssembly build tools
# are installed. Builds the solution with Visual Studio itself (devenv.com) and publishes the browser app with the
# MSBuild of Visual Studio, the way the Publish command of Visual Studio runs it. Checks the TypeScript renderer
# PalworldRandomizer.DomRenderer, its browser scripts in Browser/ and the files it copies beside its modules along the
# way: a clean build from a checkout without node_modules, .build and .publish, an incremental build that leaves the
# renderer alone, an edited style sheet and an edited component of the UI, a new, an edited, a renamed and a deleted
# renderer file, the same four steps for a style sheet, a clean and an incremental publish, a publish after adding,
# renaming and deleting a renderer file and a style sheet and after adding and deleting a browser script in a folder of
# its own under Browser/ with its own tsconfig.json, and a parallel MSBuild build of the solution with BuildCheck. After
# each step the renderer output folder must hold one JavaScript file for each renderer module, the TypeScript files
# outside Browser/, Photino/, UI/, Bundling/, Lint/, PageReports/, WireTests/ and RendererTests/ but eslint.config.ts,
# the script and the style sheet of the UI, which are bundles of the files in UI/, and the files that renderer_assets
# lists, the browser script folder of the renderer's output must hold one JavaScript file for each file under Browser/
# but the .d.ts files, the page folder of the renderer's output the page alone, the bundle folder of the renderer's
# output the scripts of the Photino host, none of them with a stale file, and the renderer must have checked and
# compiled its files exactly as often as the step needs. After each publish the folder renderer/ of the published
# wwwroot must hold the same files as the renderer output folder, the root of the published wwwroot the same JavaScript
# files as the browser script folder and no other file named after one, and the publication no TypeScript file. Visual
# Studio's design-time builds leave the renderer alone, so only the build itself runs it. Runs every step even after a
# failure, prints each failure and exits 1 when there was one.
set -uo pipefail
export MSYS_NO_PATHCONV=1
renderer=PalworldRandomizer.DomRenderer
output=".build/Release/$renderer/wwwroot"
browser_output=".build/Release/$renderer/browser"
page_output=".build/Release/$renderer/page"
page="index.html"
bundle_output=".build/Release/$renderer/bundles"
bundles=$'Photino/AppPage.js\nPhotino/host.js'
ui_bundles=$'UI/StartUI.js\nUI/UI.css'
avalonia_resources="PalworldRandomizer.Avalonia/Resources"
language_fonts="PalworldRandomizer.Browser/Fonts"
inter="$renderer/node_modules/@fontsource/inter"
publication=".publish/Browser"
published="$publication/wwwroot/renderer"
marker="$renderer: compiling and linting"
browser_published="$publication/wwwroot"
probe="$renderer/BuildProbe.ts"
renamed="$renderer/BuildProbeRenamed.ts"
ui_style="$renderer/UI/App.css"
ui_component="$renderer/UI/TitleRow/TitleRow.tsx"
style_probe="$renderer/BuildProbe.css"
style_renamed="$renderer/BuildProbeRenamed.css"
browser_probe_folder="$renderer/Browser/BuildProbe"
browser_probe="$browser_probe_folder/build-probe.ts"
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

# Writes a style sheet to the path in the first argument whose one rule shows the text in the second.
write_style() {
    printf '.build-probe::after {\n    content: "%s";\n}\n' "$2" > "$1"
}

# Prints the renderer modules as the JavaScript files that the build makes of them, one relative path a line, sorted.
renderer_scripts() {
    (cd "$renderer" && find . -name '*.ts' -not -path './node_modules/*' -not -path './Browser/*' \
        -not -path './Photino/*' -not -path './UI/*' -not -path './Bundling/*' \
        -not -path './Lint/*' -not -path './PageReports/*' \
        -not -path './WireTests/*' -not -path './RendererTests/*' -not -name '*.d.ts' \
        -not -name eslint.config.ts |
        sed 's|^\./||; s|\.ts$|.js|' | sort)
}

# Prints the files that the build copies beside the renderer modules, one relative path a line: each style sheet of the
# renderer outside UI/ at its own path, the files of the Fonts folder of PalworldRandomizer.Avalonia's resources under
# Fonts/, its other resources under Pictures/, the Noto Sans subsets of PalworldRandomizer.Browser/Fonts under
# Fonts/Noto/, and under Fonts/Inter/ the license of Fontsource's Inter, each of its style sheets that Fonts/fonts.css
# imports and the WOFF2 files that those style sheets name.
renderer_assets() {
    (cd "$renderer" && find . -name '*.css' -not -path './node_modules/*' -not -path './UI/*' |
        sed 's|^\./||')
    (cd "$avalonia_resources" && find Fonts -type f)
    (cd "$avalonia_resources" && find . -type f -not -path './Fonts/*' | sed 's|^\./|Pictures/|')
    (cd "$language_fonts" && find . -maxdepth 1 -name '*.ttf' | sed 's|^\./|Fonts/Noto/|')
    echo "Fonts/Inter/LICENSE"
    local sheet

    for sheet in $(grep -o 'Inter/[^"]*\.css' "$renderer/Fonts/fonts.css"); do
        echo "Fonts/$sheet"
        grep -o 'files/[^)]*\.woff2' "$inter/${sheet#Inter/}" | sed 's|^|Fonts/Inter/|'
    done
}

# Prints the files that the renderer output folder must hold, one relative path a line, sorted.
renderer_files() {
    { renderer_scripts; renderer_assets; echo "$ui_bundles"; } | sort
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
# copies, one file name a line, sorted.
published_root_scripts() {
    (cd "$browser_published" 2> /dev/null && find . -maxdepth 1 -type f \( -name '*.js' -o -name '*.js.*' \) |
        sed 's|^\./||' | sort) || true
}

# Fails the step named in the first argument when the files listed in the third argument, which the folder in the
# second holds, differ from those listed in the fourth.
compare_files() {
    if [ "$3" != "$4" ]; then
        fail "$1: $2 holds [${3//$'\n'/ }], not [${4//$'\n'/ }]"
    fi
}

# Fails the step named in the first argument when the file in the second does not hold the text in the third, a
# quoted string, which the fourth names.
expect_text() {
    if ! grep -q "\"$3\"" "$2" 2> /dev/null; then
        fail "$1: $2 does not hold the $4 text"
    fi
}

# Records a failure and prints it as an error annotation.
fail() {
    echo "::error::$1"
    failures+=("$1")
}

# Runs the command after the first two arguments, the step's name and the number of times the renderer must check and
# compile its files, into the step's log. Fails the step when the command fails or the count differs, then compares
# the renderer output folder with the renderer's TypeScript files and the files it copies, the browser script folder
# with the renderer's browser scripts, the page folder with the page and the bundle folder with the bundled scripts.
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

    compare_files "$name" "$output" "$(files_below "$output")" "$(renderer_files)"
    compare_files "$name" "$browser_output" "$(files_below "$browser_output")" "$(browser_scripts)"
    compare_files "$name" "$page_output" "$(files_below "$page_output")" "$page"
    compare_files "$name" "$bundle_output" "$(files_below "$bundle_output")" "$bundles"
}

# Runs a publish step with the arguments of step, then compares the published renderer folder and the scripts at the
# root of the published wwwroot as well, and fails when the publication holds a TypeScript file.
publish_step() {
    step "$@"
    compare_files "$1" "$published" "$(files_below "$published")" "$(renderer_files)"
    compare_files "$1" "the root of $browser_published" "$(published_root_scripts)" "$(browser_scripts)"
    local typescript
    typescript="$(cd "$publication" && find . -type f \( -name '*.ts' -o -name '*.tsx' \) | sort)"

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
write_style "$ui_style" bundled
step "Build after editing a style sheet of the UI" 1 visual_studio_build
expect_text "Build after editing a style sheet of the UI" "$output/UI/UI.css" bundled edited
git checkout --quiet -- "$ui_style"
sed -i 's/"title-row"/"build-probe"/' "$ui_component"
step "Build after editing a component of the UI" 1 visual_studio_build
expect_text "Build after editing a component of the UI" "$output/UI/StartUI.js" build-probe edited
git checkout --quiet -- "$ui_component"
write_module "$probe" first
step "Build after adding a file" 1 visual_studio_build
expect_text "Build after adding a file" "$output/BuildProbe.js" first new
write_module "$probe" second
step "Build after editing a file" 1 visual_studio_build
expect_text "Build after editing a file" "$output/BuildProbe.js" second edited
mv "$probe" "$renamed"
step "Build after renaming a file" 1 visual_studio_build
rm "$renamed"
step "Build after deleting a file" 1 visual_studio_build
write_style "$style_probe" first
step "Build after adding a style sheet" 0 visual_studio_build
expect_text "Build after adding a style sheet" "$output/BuildProbe.css" first new
write_style "$style_probe" second
step "Build after editing a style sheet" 0 visual_studio_build
expect_text "Build after editing a style sheet" "$output/BuildProbe.css" second edited
mv "$style_probe" "$style_renamed"
step "Build after renaming a style sheet" 0 visual_studio_build
rm "$style_renamed"
step "Build after deleting a style sheet" 0 visual_studio_build
rm -rf .publish
publish_step "Clean publish" 0 visual_studio_publish

if [ ! -f "$browser_published/index.html" ]; then
    fail "Clean publish: no $browser_published/index.html"
fi

publish_step "Incremental publish" 0 visual_studio_publish
write_module "$probe" publish
write_style "$style_probe" publish
publish_step "Publish after adding a file" 1 visual_studio_publish
expect_text "Publish after adding a file" "$published/BuildProbe.js" publish new
expect_text "Publish after adding a file" "$published/BuildProbe.css" publish new
mv "$probe" "$renamed"
mv "$style_probe" "$style_renamed"
publish_step "Publish after renaming a file" 1 visual_studio_publish
rm "$renamed" "$style_renamed"
publish_step "Publish after deleting a file" 1 visual_studio_publish
mkdir "$browser_probe_folder"
printf '{ "extends": "../tsconfig.json", "compilerOptions": { "rootDir": "." }, "include": ["*.ts"] }' \
    > "$browser_probe_folder/tsconfig.json"
write_module "$browser_probe" browser
publish_step "Publish after adding a browser script" 1 visual_studio_publish

expect_text "Publish after adding a browser script" "$browser_published/build-probe.js" browser new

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

echo "Visual Studio built and published the solution, and the renderer output, the browser scripts and the page" \
    "matched their sources each time."
