# Sourced by electron_start.sh and screenshot_app.sh. Defines stop_tree, which stops the process with the id in its
# first argument and every process below it: on Windows through taskkill with the Windows id of the process, and
# elsewhere by sending the process the signal to end, then, grace_seconds seconds later, each process below it that is left.
grace_seconds=2

# Prints the ids of the process with the id in the first argument and of every process below it, children first.
descendants() {
    local child

    for child in $(pgrep -P "$1" || true); do
        descendants "$child"
    done

    echo "$1"
}

# Stops the process with the id in the first argument and every process below it.
stop_tree() {
    local tree

    if [[ -f "/proc/$1/winpid" ]]; then
        taskkill //F //T //PID "$(< "/proc/$1/winpid")" > /dev/null 2>&1 || true
    else
        tree=$(descendants "$1")
        kill "$1" 2> /dev/null || true
        sleep "$grace_seconds"
        xargs -r kill 2> /dev/null <<< "$tree" || true
    fi
}
