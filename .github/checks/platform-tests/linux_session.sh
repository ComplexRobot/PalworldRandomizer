# Usage: bash .github/checks/platform-tests/linux_session.sh xfwm4 <command> [argument...]
# Runs the command in a desktop session of its own: Xvfb with the window manager xfwm4, in which a window that is
# dragged to the left or right edge of the screen fills that half of it. xfwm4 does so only while it moves no window to
# the next workspace there. GDK_BACKEND makes GTK apps X11 clients. Starts a D-Bus session bus, turns accessibility on,
# which starts the AT-SPI bus, waits until the window manager has claimed the X screen and runs the command with DISPLAY
# set. Prints the output of the X server and the window manager when the session does not come up or the command fails,
# and stops them either way.
set -euo pipefail
limit=30
screen=1280x800

if [[ -z "${LINUX_SESSION_BUS:-}" ]]; then
    LINUX_SESSION_BUS=1 exec dbus-run-session -- bash "$0" "$@"
fi

session=$1
shift
export GDK_BACKEND=x11
logs=$(mktemp -d "$RUNNER_TEMP/linux-session.XXXXXX")
export XDG_RUNTIME_DIR="$logs/runtime"
mkdir -m 700 "$XDG_RUNTIME_DIR"
trap 'kill $(jobs -p) 2> /dev/null || true' EXIT

# Prints the output of every process this script started in the background.
print_logs() {
    for log in "$logs"/*.txt; do
        echo "Output of $(basename "$log" .txt):"
        cat "$log"
    done
}

# Waits up to $limit seconds until the command succeeds. Fails the session with the description otherwise.
wait_for() {
    local description=$1
    shift
    local start=$SECONDS

    until "$@" > /dev/null 2>&1; do
        if ((SECONDS - start >= limit)); then
            echo "::error::$description did not come about within $limit seconds in the $session session."
            print_logs
            exit 1
        fi

        sleep 0.5
    done
}

wait_for "The AT-SPI bus turned on" gdbus call --session --dest org.a11y.Bus --object-path /org/a11y/bus \
    --method org.freedesktop.DBus.Properties.Set org.a11y.Status IsEnabled '<true>'

case "$session" in
    xfwm4)
        Xvfb -displayfd 3 -screen 0 "${screen}x24" -nolisten tcp 3> "$logs/display" > "$logs/Xvfb.txt" 2>&1 &
        wait_for "The X server" test -s "$logs/display"
        export DISPLAY=":$(< "$logs/display")"
        xfconf-query --channel xfwm4 --property /general/wrap_windows --create --type bool --set false
        xfwm4 --compositor=off > "$logs/xfwm4.txt" 2>&1 &
        ;;
    *)
        echo "::error::No Linux session named $session."
        exit 1
        ;;
esac

wait_for "The window manager's claim on the X screen" bash -c \
    'xprop -root _NET_SUPPORTING_WM_CHECK | grep -q "window id"'
echo "The $session session is up on DISPLAY $DISPLAY."
status=0
"$@" || status=$?

if ((status != 0)); then
    print_logs
fi

exit "$status"
