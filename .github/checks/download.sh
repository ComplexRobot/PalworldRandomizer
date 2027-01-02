# Usage: bash <this file> <command>...
# Runs the command, which downloads packages for the later steps of its job, and prints its output. Ends it after limit
# seconds, because a download can stand still or crawl. Fails when that happens and when the output shows a network
# fault or a fault of the server by the words that network_fault matches. After any other failure, such as that of a
# broken project file or a network fault in other words, it only warns and passes, because the job starts again when
# this step fails. Then the next step that needs the packages shows the failure. The job starts again after all when
# that step gets the machine ready too.
# The script takes up to 250 seconds, and the steps of tests.yml that call it need a time limit above that.
set -euo pipefail
source "$(dirname "$0")/library_network.sh"
limit=240
kill_after=10
log=$(mktemp)

# The words of both npm and NuGet, more of npm, more of NuGet with its number for a source out of reach, and those of
# Cargo.
network_fault+="|$registry_fault|Timed out|npm error network|npm error code (E429|EINTEGRITY|ERR_SOCKET_TIMEOUT)"
network_fault+="|NU1301|Failed to (download package|retrieve information)|does not indicate success: (408|429)"
network_fault+="|spurious network error|failed to download|failed to get successful HTTP response"
network_fault+="|Could not resolve host"
limiter=(timeout --kill-after="$kill_after" "$limit")

# macOS has no timeout, so the time limit of the step ends a download there.
if ! command -v timeout > /dev/null; then
    limiter=(env)
fi

status=0
"${limiter[@]}" "$@" > "$log" 2>&1 || status=$?
cat "$log"

if ((status == 124 || status == 137)); then
    echo "::error::This download did not end within $limit seconds: $*"
    exit 1
elif ((status != 0)) && grep -qE "$network_fault" "$log"; then
    echo "::error::This download failed with exit code $status: $*"
    exit 1
elif ((status != 0)); then
    echo "::warning::This download failed with exit code $status, and its output names no known network fault: $*"
fi
