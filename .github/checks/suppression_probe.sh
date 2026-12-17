# Trial for #161, not for landing. Runs one probe of how the tools report source suppressions
# that suppress nothing:
#   sarif             rebuilds each project with a SARIF 2.1 error log and sets the
#                     suppressions against its results
#   format-style      runs dotnet format style for IDE0079 and prints its output and report
#   format-analyzers  runs dotnet format analyzers for IDE0079 and prints its output and report
set -euo pipefail
case "$1" in
    sarif)
        mkdir -p "$RUNNER_TEMP/sarif"
        dotnet build PalworldRandomizer.slnx -tl:off -v:minimal --no-incremental \
            "-p:CustomAfterMicrosoftCommonTargets=$(cygpath -w "$PWD/.github/checks/suppression_probe.props")"
        python .github/checks/suppression_probe.py "$RUNNER_TEMP/sarif"
        ;;
    format-style | format-analyzers)
        status=0
        output=$(dotnet format "${1#format-}" PalworldRandomizer.slnx --no-restore --diagnostics IDE0079 \
            --severity info --verify-no-changes --report "$RUNNER_TEMP/$1" --verbosity diagnostic 2>&1) || status=$?
        echo "$output"
        echo "dotnet format ${1#format-} exited $status."
        echo "Output lines that name IDE0079:"
        grep IDE0079 <<< "$output" || echo "(none)"
        echo "Report:"
        cat "$RUNNER_TEMP/$1/format-report.json" || echo "(no report file)"
        exit "$status"
        ;;
esac
