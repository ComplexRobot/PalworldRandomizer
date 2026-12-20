# Usage: bash .github/checks/check_cases.sh <check>, in the check's job of tests.yml after the check's own step and
# after the tracked text files are listed, where the check is format, line-length, indentation, line-endings,
# trailing-whitespace, file-types, inline-scripts, connecting-phrases, intensifiers, american-spelling, empty-phrases,
# abbreviations or browser-publication. The writing checks and abbreviations need PYTHONPATH set as for their own step,
# and trailing-whitespace needs it set as for its own step.
# Runs the check's script once for each of its cases below and keeps each run's log apart. Each case writes its files
# and a files.txt of its own into its own folder under $RUNNER_TEMP/check-cases and runs the script with RUNNER_TEMP
# set to that folder. The script runs in the case's folder, where a check that reads the files from git finds them
# committed to a repo of their own. indentation, the writing checks and abbreviations need the TypeScript parser, the
# csharp-rules tool or the wordlist of the repo, so their cases run the script at the top of the repo and write their
# files under .build/check-cases, which git ignores, and delete them after the last case.
# A passing case exits 0 and prints no error annotation. A failing case exits nonzero and prints no error annotation
# but the lines it names. Each case prints each line it names exactly once. The cases are:
# - format: a formatted C# file passes; a line indented by three spaces fails; a repo with no C# file fails;
# - line-length: lines of 120 characters pass, and the npm lockfile may hold longer ones; a line of 121 characters
#     fails; an empty files.txt fails, since it leaves out the lockfile;
# - indentation: four spaces and the star of a documentation comment pass; three spaces fail; a tab fails; an empty
#     files.txt fails; a files.txt with no TypeScript file fails;
# - line-endings: line feeds pass; a carriage return fails; a byte order mark fails;
# - trailing-whitespace: lines without a trailing space pass; a trailing space fails; a trailing tab fails; a section
#     that sets trim_trailing_whitespace to false fails; an empty files.txt fails;
# - file-types: files that .gitattributes declares text or binary pass; an undeclared file fails; a catch-all line
#     fails; a JavaScript file in the renderer fails; a commit with no file fails, since it holds no .gitattributes;
# - inline-scripts: one line of script per run passes; a folded block fails; a block of two lines fails; a workflow
#     with no run fails;
# - connecting-phrases, intensifiers, empty-phrases and american-spelling: a Python file and a C# file with plain
#     prose pass; the Python file with one phrase of the check, or one British spelling, fails; an empty files.txt
#     fails;
# - abbreviations: a Python class named HtmlParser passes; HTMLParser fails; an empty files.txt fails;
# - browser-publication: verify passes on the files that record listed; a file changed after record fails; an empty
#     list fails; a missing list fails; record fails on a publication with no file.
# Prints each run's log and each case that did not end as it must, and exits 1 when there was one, or 2 on an unknown
# check.
set -uo pipefail
check="${1:-}"
checks="$PWD/.github/checks"
cases="$RUNNER_TEMP/check-cases/$check"
in_repo=".build/check-cases/$check"
identity=(-c user.name="Check cases" -c user.email=check-cases@users.noreply.github.com)
lockfile=PalworldRandomizer.DomRenderer/package-lock.json
failures=()
rm -rf "$cases" "$in_repo"
mkdir -p "$cases"

# A C# file formatted as .editorconfig requires, with documentation comments and no final line break.
csharp='namespace Cases;

/// <summary>
/// The class of the case.
/// </summary>
internal static class Case {
    /// <summary>
    /// Returns one.
    /// </summary>
    internal static int One() => 1;
}'

# Records a failure and prints it as an error annotation.
fail() {
    echo "::error::$1"
    failures+=("$1")
}

# Starts the case named in the first argument, with an empty files.txt in its temp folder. Sets place to the folder
# that the check runs in and prefix to the folder of the case's files within it. With repo as the second argument the
# check runs at the top of the repo and the files lie under .build/check-cases, and otherwise both are the case's own
# folder.
start_case() {
    name="$1"
    folder="$cases/$(echo "$name" | tr ' ' '-')"
    mkdir -p "$folder/temp"
    : > "$folder/temp/files.txt"

    if [ "${2:-}" = repo ]; then
        place="$PWD"
        prefix="$in_repo/$(basename "$folder")/"
    else
        place="$folder/files"
        prefix=""
    fi

    mkdir -p "$place/$prefix"
}

# Writes the second argument to the file at the path in the first argument within the case's files and lists the
# file in files.txt. Writes it with printf %b, so that \t, \r and \xHH stand for their bytes.
put() {
    local path="$prefix$1"
    mkdir -p "$(dirname "$place/$path")"
    printf '%b' "$2" > "$place/$path"
    echo "$path" >> "$folder/temp/files.txt"
}

# Commits every file in the case's folder to a new git repo there, or an empty commit when it holds none.
commit() {
    if ! { git -C "$place" init -q && git -C "$place" add -A &&
        git -C "$place" "${identity[@]}" commit -q --allow-empty -m Case; }; then
        fail "$name: committing the files of the case failed"
    fi
}

# Runs the record step of browser_publication.sh on the case's files, into a log of its own.
record() {
    if ! (cd "$place" && bash "$checks/browser_publication.sh" record) > "$folder/record.log" 2>&1; then
        cat "$folder/record.log"
        fail "$name: recording the browser publication failed"
    fi
}

# Runs the command in the array command in place, with RUNNER_TEMP set to the case's temp folder, into the case's own
# log. The first argument is pass or fail, and each further argument is a line that the log must hold exactly once.
# Any other error annotation in the log fails the case.
run_case() {
    local expected="$1" log="$folder/check.log" status line count others
    shift
    echo "::group::$name"
    (cd "$place" && RUNNER_TEMP="$folder/temp" "${command[@]}") > "$log" 2>&1
    status=$?
    cat "$log"
    echo "::endgroup::"
    echo "$name: the check exited $status"

    if [ "$expected" = pass ] && [ "$status" -ne 0 ]; then
        fail "$name: the check exited $status, not 0"
    elif [ "$expected" = fail ] && [ "$status" -eq 0 ]; then
        fail "$name: the check exited 0, not nonzero"
    fi

    for line in "$@"; do
        count="$(grep -c -F -x -- "$line" "$log")"

        if [ "$count" -ne 1 ]; then
            fail "$name: $count lines read \"$line\", not 1"
        fi
    done

    others="$(grep -e '^::error::' "$log" | grep -v -F -x -f <(printf '%s\n' "$@"))"

    if [ -n "$others" ]; then
        fail "$name: other error annotations than the expected ones: $others"
    fi
}

format_cases() {
    command=(bash "$checks/format.sh")
    start_case "Formatted C#"
    put Case.cs "$csharp"
    cp .editorconfig global.json "$place"
    commit
    run_case pass "1 tracked C# files."
    start_case "Three spaces of indentation"
    put Case.cs "${csharp/    internal static int/   internal static int}"
    cp .editorconfig global.json "$place"
    commit
    run_case fail "::error::dotnet format changed the tracked C# files above."
    start_case "No C# file"
    cp .editorconfig global.json "$place"
    commit
    run_case fail "::error::No single 'Formatted N of M files.' line with M above 0 and at least 0."
}

line_length_cases() {
    local longest
    longest="$(printf '%120s' '' | tr ' ' x)"
    command=(python -B "$checks/line_length.py")
    start_case "Lines of 120 characters"
    put "$lockfile" "{\"name\": \"$longest$longest\"}\n"
    put case.txt "$longest\n"
    run_case pass "No line over 120 characters in any text file but $lockfile."
    start_case "A line of 121 characters"
    put "$lockfile" "{}\n"
    put case.txt "${longest}x\n"
    run_case fail "::error::1 lines over 120 characters in text files" "case.txt:1: 121 characters: ${longest}x"
    start_case "No text file"
    run_case fail "::error::$lockfile, the one file left out, is not a tracked text file"
}

indentation_cases() {
    local typescript='/**\n * The value of the case.\n */\nexport const caseValue = 1;\n'
    command=(python -B "$checks/indentation.py")
    start_case "Four spaces" repo
    put case.ts "$typescript"
    put case.txt 'one\n    two\n'
    run_case pass "2 text files checked, 1 of them TypeScript." \
        "No tab, and every indentation is a multiple of four spaces, two in workflow files, or a documentation star \
one column right of its comment's opening slash."
    start_case "Three spaces" repo
    put case.ts "$typescript"
    put case.txt 'one\n   two\n'
    run_case fail "::error::1 indentation problems" "${prefix}case.txt:2: 3 leading spaces: '   two'"
    start_case "A tab" repo
    put case.ts "$typescript"
    put case.txt 'one\n\ttwo\n'
    run_case fail "::error::1 indentation problems" "${prefix}case.txt:2: tab character: '\\ttwo'"
    start_case "No text file" repo
    run_case fail "::error::files.txt lists no text file to check"
    start_case "No TypeScript file" repo
    put case.txt 'one\n    two\n'
    run_case fail "::error::files.txt lists no TypeScript file to check"
}

line_endings_cases() {
    command=(python -B "$checks/line_endings.py")
    start_case "Line feeds"
    put case.txt 'one\ntwo\n'
    run_case pass "No text file holds a carriage return or starts with a byte order mark."
    start_case "A carriage return"
    put case.txt 'one\r\ntwo\n'
    run_case fail "::error::1 files hold a carriage return" "case.txt: 1 carriage returns"
    start_case "A byte order mark"
    put case.txt '\xef\xbb\xbfone\ntwo\n'
    run_case fail "::error::1 files start with a byte order mark" "case.txt"
}

trailing_whitespace_cases() {
    local config='root = true\n\n[*]\ntrim_trailing_whitespace = true\n'
    command=(python -B "$checks/trailing_whitespace.py")
    start_case "No trailing space"
    put .editorconfig "$config"
    put case.txt 'one\ntwo\n'
    commit
    run_case pass "trim_trailing_whitespace is true for every text file, and no line ends in a space or tab."
    start_case "A trailing space"
    put .editorconfig "$config"
    put case.txt 'one \ntwo\n'
    commit
    run_case fail "::error::1 lines end in a space or tab in text files" "case.txt:1: ends in a space or tab: 'one '"
    start_case "A trailing tab"
    put .editorconfig "$config"
    put case.txt 'one\t\ntwo\n'
    commit
    run_case fail "::error::1 lines end in a space or tab in text files" \
        "case.txt:1: ends in a space or tab: 'one\\t'"
    start_case "The setting false"
    put .editorconfig "$config\n[*.txt]\ntrim_trailing_whitespace = false\n"
    put case.txt 'one\ntwo\n'
    commit
    run_case fail "::error::1 text files do not have trim_trailing_whitespace = true in .editorconfig" \
        "case.txt: trim_trailing_whitespace is 'false', not true"
    start_case "No text file"
    commit
    run_case fail "::error::files.txt lists no text file"
}

file_types_cases() {
    local attributes='*.txt text eol=lf\n*.png binary\n.gitattributes text eol=lf\n'
    local renderer=PalworldRandomizer.DomRenderer/
    command=(python -B "$checks/file_types.py")
    start_case "Every file declared"
    put .gitattributes "$attributes"
    put case.txt 'one\n'
    put case.png 'one\n'
    commit
    run_case pass "3 files checked: 2 declared text, 1 declared binary." \
        "Every file is declared text eol=lf or binary by its own line in .gitattributes, and $renderer holds no \
JavaScript."
    start_case "An undeclared file"
    put .gitattributes "$attributes"
    put case.dat 'one\n'
    commit
    run_case fail "::error::1 files are not declared text eol=lf or binary" \
        "case.dat: no line in .gitattributes covers this file"
    start_case "A catch-all line"
    put .gitattributes "$attributes* text eol=lf\n"
    put case.txt 'one\n'
    commit
    run_case fail "::error::.gitattributes must name each file type, with no catch-all line" \
        ".gitattributes:4: catch-all pattern *"
    start_case "JavaScript in the renderer"
    put .gitattributes "$attributes*.js text eol=lf\n"
    put "${renderer}case.js" 'one();\n'
    commit
    run_case fail \
        "::error::1 JavaScript files in $renderer, which compiles its JavaScript from TypeScript" "${renderer}case.js"
    start_case "No file"
    commit
    run_case fail "::error::.gitattributes must name each file type, with no catch-all line" ".gitattributes: missing"
}

inline_scripts_cases() {
    local workflow=.github/workflows/tests.yml steps
    steps='jobs:
    case:
        steps:
            - run: echo one
            - run: |
                echo two
'
    command=(python -B "$checks/inline_scripts.py")
    start_case "One line of script per run"
    put "$workflow" "$steps"
    run_case pass "2 run: values checked."
    start_case "A folded block"
    put "$workflow" "${steps/run: |/run: >}"
    run_case fail "::error::$workflow line 5: 1 lines of script"
    start_case "A block of two lines"
    put "$workflow" "$steps                echo three\n"
    run_case fail "::error::$workflow line 5: 2 lines of script"
    start_case "No run"
    put "$workflow" 'jobs:\n    case:\n        steps: []\n'
    run_case fail "::error::No run: step found in $workflow"
}

# Runs the cases of the writing check named by check. Each failing case plants the phrase or spelling of the check
# with a sed script on the first line of the Python file.
writing_cases() {
    local python='# Writes the color of the case so that the check reads it.
color = "gray"' where="comments, Markdown documents, HTML files and .txt files" what edit match
    command=(python -B "$checks/writing.py" "$check")

    case "$check" in
        connecting-phrases)
            what="connecting phrases"
            edit='1s/so that the check reads/in order to have the check read/'
            match="in order to" ;;
        intensifiers)
            what=intensifiers
            edit='1s/Writes the color/Writes the very color/'
            match=very ;;
        empty-phrases)
            what="empty phrases"
            edit='1s/Writes the color/There is the color/'
            match="There is" ;;
        american-spelling)
            what="British spellings"
            where="comments, Markdown documents, HTML files, .txt files, declared names, string literals"
            where+=" and regex patterns"
            edit='1s/\(colo\)r/\1ur/'
            match="$(sed "$edit" <<< color)" ;;
    esac

    start_case "Plain prose" repo
    put case.py "$python"
    put Case.cs "$csharp"
    run_case pass "No $what in $where."
    start_case "One match" repo
    put case.py "$(sed "$edit" <<< "$python")"
    put Case.cs "$csharp"
    run_case fail "::error::1 $what in $where" "${prefix}case.py:1: $match"
    start_case "No text file" repo
    run_case fail "::error::files.txt lists no text file"
}

abbreviations_cases() {
    local python='# Parses the case.
class HtmlParser:
    pass'
    command=(python -B "$checks/abbreviations.py")
    start_case "An abbreviation as a word" repo
    put case.py "$python"
    put Case.cs "$csharp"
    run_case pass
    start_case "An abbreviation in capitals" repo
    put case.py "${python/HtmlParser/HTMLParser}"
    put Case.cs "$csharp"
    run_case fail "::error::1 declared names with an abbreviation that breaks the names rule" \
        "${prefix}case.py:2: HTMLParser (Python ClassDef): HTML"
    start_case "No text file" repo
    run_case fail "::error::files.txt lists no text file"
}

browser_publication_cases() {
    local page=.publish/Browser/wwwroot/index.html list=.publish/Browser/published-files.txt
    command=(bash "$checks/browser_publication.sh" verify)
    start_case "The recorded files"
    put "$page" '<p>One</p>\n'
    record
    run_case pass \
        "The browser publication holds the 1 files that browser-start published, each with the same checksum and size."
    start_case "A file changed after record"
    put "$page" '<p>One</p>\n'
    record
    put "$page" '<p>Two</p>\n'
    run_case fail "::error::The downloaded browser publication differs from the one browser-start published."
    start_case "An empty list"
    put "$page" '<p>One</p>\n'
    put "$list" ''
    run_case fail "::error::The browser publication holds no list of its files at $list."
    start_case "No list"
    put "$page" '<p>One</p>\n'
    run_case fail "::error::The browser publication holds no list of its files at $list."
    command=(bash "$checks/browser_publication.sh" record)
    start_case "No published file"
    mkdir -p "$place/.publish/Browser/wwwroot"
    run_case fail "::error::The browser publication in .publish/Browser/wwwroot holds no file."
}

case "$check" in
    format) format_cases ;;
    line-length) line_length_cases ;;
    indentation) indentation_cases ;;
    line-endings) line_endings_cases ;;
    trailing-whitespace) trailing_whitespace_cases ;;
    file-types) file_types_cases ;;
    inline-scripts) inline_scripts_cases ;;
    connecting-phrases | intensifiers | american-spelling | empty-phrases) writing_cases ;;
    abbreviations) abbreviations_cases ;;
    browser-publication) browser_publication_cases ;;
    *) echo "::error::Usage: bash .github/checks/check_cases.sh <check>, where the check is one named at the top of \
the script"
        exit 2 ;;
esac

rm -rf "$in_repo"

if [ "${#failures[@]}" -gt 0 ]; then
    echo "::error::${#failures[@]} cases of $check did not end as they must"
    printf '%s\n' "${failures[@]}"
    exit 1
fi

echo "Every case of $check passed or failed as it must."
