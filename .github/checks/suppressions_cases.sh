# Usage: bash .github/checks/suppressions_cases.sh, in the Unnecessary suppressions job after the WebAssembly build
# tools are installed and the tracked text files are listed. The step before it runs the rule unnecessary-suppressions
# on the clean tree. Runs the rule once for each case below, planted in tracked C# files and undone with git before
# the next, and keeps each run's log apart:
# - a pragma and a SuppressMessage attribute that suppress nothing fail, each with its line once;
# - a pragma that only the Release build needs, around a return that #if !DEBUG makes unreachable, a pragma that only
#   a publish of the desktop host with its publish profiles needs, around a read of Assembly.Location, and a pragma
#   that only the Debug build needs pass.
# A case that must pass exits 0, and a case that must fail exits nonzero and prints each of its lines exactly once.
# Prints each run's log and each case that did not end as it must, with each line of a case that must pass that names
# a planted file, and exits 1 when there was one.
set -uo pipefail
logs="$RUNNER_TEMP/suppressions-cases"
wpf=PalworldRandomizer.Wpf/Program.cs
desktop=PalworldRandomizer.Desktop/Program.cs
planted=("$wpf" "$desktop")
wpf_builds="PalworldRandomizer.Wpf in Debug, PalworldRandomizer.Wpf in Release"
failures=()
mkdir -p "$logs"

# Records a failure and prints it as an error annotation.
fail() {
    echo "::error::$1"
    failures+=("$1")
}

# Adds the members that it reads from its input to the end of the one class of the C# file in the first argument,
# whose last line closes that class.
add_members() {
    sed -i '$d' "$1"
    cat >> "$1"
    printf '}' >> "$1"
}

# Prints the number of the last line of the file in the first argument that holds the text in the second.
line_of() {
    grep -n -F -- "$2" "$1" | tail -n 1 | cut -d : -f 1
}

# Runs the rule unnecessary-suppressions for the case named in the first argument into the case's own log and then
# undoes the planted change. The second argument is pass or fail, and each further argument is a line that the log
# must hold exactly once. Fails the case when nothing was planted, and names each line of the log of a case that must
# pass but failed that names a planted file.
run_case() {
    local name="$1" expected="$2" log status line count
    shift 2
    log="$logs/$(echo "$name" | tr ' ' '-').log"

    if git diff --quiet -- "${planted[@]}"; then
        fail "$name: planting the case changed nothing"
    fi

    git diff -- "${planted[@]}"
    echo "::group::$name"
    bash .github/checks/csharp_rules.sh unnecessary-suppressions > "$log" 2>&1
    status=$?
    cat "$log"
    echo "::endgroup::"
    git checkout -q -- "${planted[@]}"
    echo "$name: the rule unnecessary-suppressions exited $status"

    if [ "$expected" = pass ] && [ "$status" -ne 0 ]; then
        fail "$name: the rule unnecessary-suppressions exited $status, not 0"

        while IFS= read -r line; do
            fail "$name: $line"
        done < <(grep -F -e "${planted[0]}" -e "${planted[1]}" "$log")
    elif [ "$expected" = fail ] && [ "$status" -eq 0 ]; then
        fail "$name: the rule unnecessary-suppressions exited 0, not nonzero"
    fi

    for line in "$@"; do
        count="$(grep -c -F -x -- "$line" "$log")"

        if [ "$count" -ne 1 ]; then
            fail "$name: $count lines read \"$line\", not 1"
        fi
    done
}

sed -i '1i using System.Diagnostics.CodeAnalysis;' "$wpf"
add_members "$wpf" <<'MEMBERS'

    /// <summary>
    /// One, under a SuppressMessage attribute that suppresses nothing.
    /// </summary>
    /// <returns>One.</returns>
    [SuppressMessage("Usage", "CA2201:Do not raise reserved exception types", Justification = "A case.")]
    public static int One() => 1;

    /// <summary>
    /// Two, under a pragma that suppresses nothing.
    /// </summary>
    /// <returns>Two.</returns>
    public static int Two() =>
#pragma warning disable CS0168 // A case of the check.
        2;
#pragma warning restore CS0168
MEMBERS
attribute_line="$(line_of "$wpf" '[SuppressMessage(')"
pragma_line="$(line_of "$wpf" '#pragma warning disable CS0168')"
run_case "Suppressions that suppress nothing" fail \
    "$wpf($attribute_line): [SuppressMessage] for CA2201 suppresses nothing that the compiler reported in $wpf_builds" \
    "$wpf($pragma_line): #pragma warning disable CS0168 suppresses nothing that the compiler reported in $wpf_builds"
add_members "$wpf" <<'MEMBERS'

    /// <summary>
    /// The name of the build, given its name in a Debug build.
    /// </summary>
    /// <param name="name">The name in a Debug build.</param>
    /// <returns>The name of the build.</returns>
    public static string ReleaseName(string name) {
        string shown = name.Trim();
#if !DEBUG
        return "Release";
#endif
#pragma warning disable CS0162 // Only the Release build reports the return below as unreachable.
        return shown;
#pragma warning restore CS0162
    }

    /// <summary>
    /// The name of the build, given its name in a Release build.
    /// </summary>
    /// <param name="name">The name in a Release build.</param>
    /// <returns>The name of the build.</returns>
    public static string DebugName(string name) {
        string shown = name.Trim();
#if DEBUG
        return "Debug";
#endif
#pragma warning disable CS0162 // Only the Debug build reports the return below as unreachable.
        return shown;
#pragma warning restore CS0162
    }
MEMBERS
add_members "$desktop" <<'MEMBERS'

    /// <summary>
    /// The path of the app's assembly file.
    /// </summary>
    /// <returns>The path of the assembly file.</returns>
    public static string AssemblyPath() =>
#pragma warning disable IL3000 // Only a single-file publish reports the read of the location.
        typeof(Program).Assembly.Location;
#pragma warning restore IL3000
MEMBERS
run_case "Suppressions that only Release, a desktop publish or Debug needs" pass

if [ "${#failures[@]}" -gt 0 ]; then
    echo "::error::${#failures[@]} cases of the rule unnecessary-suppressions did not end as they must"
    printf '%s\n' "${failures[@]}"
    exit 1
fi

echo "Every case of the rule unnecessary-suppressions passed or failed as it must, with each of its lines once."
