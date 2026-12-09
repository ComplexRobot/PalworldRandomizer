# Serves the published browser app from .publish/Browser/wwwroot on 127.0.0.1 and loads it in headless
# Chromium. Passes when the page then holds a canvas and its splash screen is closed, which the app
# does once it runs. Fails otherwise, and then prints the page and Chromium's log with the console
# messages. Chromium gets 60 seconds of page time. Stops the server either way.
set -euo pipefail
address="http://127.0.0.1:8765/"
python3 -m http.server 8765 --bind 127.0.0.1 --directory .publish/Browser/wwwroot > "$RUNNER_TEMP/server.txt" 2>&1 &
server=$!
trap 'kill "$server"' EXIT
curl --silent --output /dev/null --retry 10 --retry-connrefused "$address"
page=$(timeout 180 chromium --headless --no-sandbox --enable-logging=stderr --virtual-time-budget=60000 \
    --dump-dom "$address" 2> "$RUNNER_TEMP/chromium.txt") || true

if grep -q "<canvas" <<< "$page" && grep -q "splash-close" <<< "$page"; then
    echo "The browser app started: the page holds a canvas and the splash screen is closed."
    exit 0
fi
echo "::error::The browser app did not start: no canvas, or the splash screen is still open."
echo "The page:"
echo "$page"
echo "Chromium's log:"
cat "$RUNNER_TEMP/chromium.txt"
exit 1
