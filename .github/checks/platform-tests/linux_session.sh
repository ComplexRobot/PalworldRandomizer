# Usage: bash .github/checks/platform-tests/linux_session.sh <xfwm4 or mutter> <command> [argument...]
# Runs the command in a desktop session of its own: Xvfb with the window manager xfwm4, or GNOME's compositor mutter,
# headless, with its Xwayland. In both, a window that is dragged to the left or right edge of the screen fills that half
# of it: xfwm4 does so only while it moves no window to the next workspace there, and mutter once a setting turns it on,
# as GNOME does. GDK_BACKEND makes GTK apps X11 clients in both. Starts a D-Bus session bus, turns accessibility on,
# which starts the AT-SPI bus, hands the bus the display of mutter for the services it starts, waits until the window
# manager has claimed the X screen and runs the command with DISPLAY set. Prints the output of the X server and the
# window manager when the session does not come up or the command fails, and stops them either way.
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
# The pattern of the authority file that mutter writes for its Xwayland.
authority="$XDG_RUNTIME_DIR/.mutter-Xwaylandauth.*"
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

# The Wayland display of mutter, as mutter names it in its output.
wayland_display() {
    sed -nE "s/.*Using Wayland display name '([^']+)'.*/\1/p" "$logs/mutter.txt"
}

# Whether mutter named its public X11 display and wrote the authority file for it.
xwayland_ready() {
    [[ -n $(mutter_display) ]] && compgen -G "$authority"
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
    mutter)
        gsettings set org.gnome.mutter edge-tiling true
        mutter --headless --wayland --virtual-monitor "$screen" > "$logs/mutter.txt" 2>&1 &
        wait_for "Xwayland's display" xwayland_ready
        DISPLAY=$(mutter_display)
        XAUTHORITY=$(compgen -G "$authority")
        export DISPLAY XAUTHORITY
        # The desktop portal that the session bus starts must reach mutter itself. Through Xwayland it would wait for
        # Xwayland while Xwayland waits for the portal to allow the input of XTEST, and every X client would hang.
        dbus-update-activation-environment XDG_RUNTIME_DIR "WAYLAND_DISPLAY=$(wayland_display)"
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
