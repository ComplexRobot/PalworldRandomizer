# Usage: bash .github/checks/real-app-tests/mac_tools.sh <folder with the files of native_part.sh>
# Gets a Mac of GitHub ready for the tests, also one that has just tested another pull request and that clean_mac.py
# cleaned: names the folder of its .NET to the later steps, refuses the alert about local networks that can lie over the
# app, closes each message that an app left there, and makes the icons in the Dock small. On an Intel Mac, on which the
# tests in Safari run, it also switches off the programs of macOS that crash there, and opens Safari once. Fails when
# the Dock stays as high as before, when one of the programs or Safari still runs at the end of its time, or when
# Safari shows no page.
set -euo pipefail
tools=$1
wait_seconds=30
safari_seconds=90
icon_size=24

# The code with which launchctl says that it does not know a program.
unknown_program=113

# Waits for the seconds of the first argument until the command after the description passes.
wait_until() {
    local end=$((SECONDS + $1))

    until "${@:3}"; do
        if ((SECONDS > end)); then
            echo "::error::$2: not within $1 seconds."
            exit 1
        fi

        sleep 0.1
    done
}

# Prints how much of the screen the Dock takes from below, 0 while none runs.
dock_height() {
    osascript -l JavaScript -e \
        'ObjC.import("AppKit"); Math.round($.NSScreen.screens.objectAtIndex(0).visibleFrame.origin.y)'
}

# Passes when the Dock shows and is lower than the first argument.
is_dock_lower() {
    local height
    height=$(dock_height)
    ((height > 0 && height < $1))
}

# Passes when launchctl does not know the program of the user's session.
is_gone() {
    local code=0
    launchctl print "$1" > /dev/null 2>&1 || code=$?
    ((code == unknown_program))
}

# Passes when the program of the number, which this script started, has ended.
has_ended() {
    ! kill -0 "$1" 2> /dev/null
}

# Passes when no program has the name.
is_closed() {
    ! pgrep -x "$1" > /dev/null
}

# The app finds the .NET of a Mac of GitHub only through this variable.
echo "DOTNET_ROOT=$HOME/.dotnet" >> "$GITHUB_ENV"

if alerts=$(pgrep -x UserNotificationCenter); then
    "$tools/DragSource" alerts "$alerts"
    # It also shows the messages of an app, and keeps them when the app is killed. It may have ended by itself.
    kill -KILL "$alerts" || true
fi

# A full Dock makes its icons smaller for each further one, so that the free area of the screen grows while an app
# starts. With small icons it has room for more of them.
height=$(dock_height)
defaults write com.apple.dock tilesize -int "$icon_size"
killall Dock
wait_until "$wait_seconds" "A Dock lower than $height points" is_dock_lower "$height"

# iconservicesagent and Spotlight crash on these Macs again and again when they draw. While macOS waits to start the
# first one again (actions/runner-images#14751), no dialog for a file opens and no drag with an icon ends. Spotlight
# takes the keyboard from Safari for a moment at each start.
if [[ $(uname -m) == x86_64 ]]; then
    for program in com.apple.iconservices.iconservicesagent com.apple.Spotlight; do
        service=gui/$UID/$program
        launchctl bootout "$service" || echo "launchctl did not switch off $program at once."
        wait_until "$wait_seconds" "The end of $program" is_gone "$service"
    done

    # The first start of Safari on a new Mac takes up to 40 seconds, and each later one a second.
    port=8847
    headers='HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Length: 20\r\nConnection: close\r\n\r\n'
    printf "$headers<title>Ready</title>" | nc -l 127.0.0.1 "$port" > /dev/null &
    server=$!
    open -a Safari "http://127.0.0.1:$port"
    wait_until "$safari_seconds" "The first page in Safari" has_ended "$server"
    wait "$server"
    killall Safari
    wait_until "$safari_seconds" "The end of Safari" is_closed Safari
fi