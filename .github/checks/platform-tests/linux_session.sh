# Usage: bash .github/checks/platform-tests/linux_session.sh <xfwm4 or mutter> <executable>
# Runs the live tests of the Linux driver against the executable in a desktop session of its own: Xvfb with the window
# manager xfwm4, or GNOME's compositor mutter, headless, with its Xwayland. The app is an X11 client in both. Starts a
# D-Bus session bus, turns accessibility on, which starts the AT-SPI bus, waits until the window manager has claimed
# the X screen and runs the tests with the system's Python, which holds the X library and the AT-SPI bindings. Prints
# the output of the X server and the window manager when the session does not come up or a test fails, and stops them
# either way.
set -euo pipefail
limit=30

if [[ -z "${LINUX_SESSION_BUS:-}" ]]; then
    LINUX_SESSION_BUS=1 exec dbus-run-session -- bash "$0" "$@"
fi

session=$1
PALWORLD_EXECUTABLE=$(realpath "$2")
export PALWORLD_EXECUTABLE
here=$(dirname "$0")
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

# The public X11 display of mutter's Xwayland, as mutter names it in its output.
mutter_display() {
    sed -nE 's/.*Using public X11 display (:[0-9]+),.*/\1/p' "$logs/mutter.txt"
}

# Whether mutter named its public X11 display and wrote the authority file for it.
xwayland_ready() {
    [[ -n $(mutter_display) ]] && compgen -G "$XDG_RUNTIME_DIR/.mutter-Xwaylandauth.*"
}

wait_for "The AT-SPI bus turned on" gdbus call --session --dest org.a11y.Bus --object-path /org/a11y/bus \
    --method org.freedesktop.DBus.Properties.Set org.a11y.Status IsEnabled '<true>'

case "$session" in
    xfwm4)
        Xvfb -displayfd 3 -screen 0 1280x800x24 -nolisten tcp 3> "$logs/display" > "$logs/Xvfb.txt" 2>&1 &
        wait_for "The X server" test -s "$logs/display"
        export DISPLAY=":$(< "$logs/display")"
        xfwm4 --compositor=off > "$logs/xfwm4.txt" 2>&1 &
        ;;
    mutter)
        mutter --headless --wayland --virtual-monitor 1280x800 > "$logs/mutter.txt" 2>&1 &
        wait_for "Xwayland's display" xwayland_ready
        DISPLAY=$(mutter_display)
        XAUTHORITY=$(compgen -G "$XDG_RUNTIME_DIR/.mutter-Xwaylandauth.*")
        export DISPLAY XAUTHORITY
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
/usr/bin/python3 -B -W error -m unittest discover -v -s "$here" -p 'linux_live_*.py' || status=$?
trial_failures=0
trial_runs=$([[ $session == mutter ]] && echo 150 || echo 30)
trial_case=linux_live_driver.WindowTests.test_a_click_on_another_window_takes_the_foreground

for ((run = 1; run <= trial_runs; run++)); do
    echo "TRIAL RUN $session $run"
    (cd "$here" && TRIAL_SESSION=$session /usr/bin/python3 -B -W error -m unittest "$trial_case") ||
        trial_failures=$((trial_failures + 1))
done

echo "TRIAL FAILURES $session $trial_failures of $trial_runs"

if ((status != 0)); then
    print_logs
fi

exit "$status"
