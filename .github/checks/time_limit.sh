# Sourced by download.sh, base_app_download.sh and desktop_crates.sh, because a download can stand still or crawl.
limit=240
kill_after=10

# Runs the command, and ends it with every process that it started once the script that sources this file has run for
# limit seconds. Fails with 124 or 137 then. So such a script takes up to limit and kill_after seconds, whatever the
# number of its downloads. macOS has no timeout, so the one who starts the script there has to end it.
limited() {
    local left=$((limit - SECONDS))

    if ! command -v timeout > /dev/null; then
        "$@"
    elif ((left > 0)); then
        timeout --kill-after="$kill_after" "$left" "$@"
    else
        return 124
    fi
}
