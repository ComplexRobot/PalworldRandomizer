# Serves the published browser app from .publish/Browser/wwwroot on 127.0.0.1 and loads it in headless
# Chromium. Passes when the page then holds a canvas and its splash screen is closed, which the app
# does once it runs, and Chromium's log holds no uncaught error. Fails otherwise, and then prints the
# page, Chromium's log with the console messages and the web server's log. Chromium gets 60 seconds
# of page time. Stops the server either way.
set -euo pipefail
address="http://127.0.0.1:8765/"
server_log="$RUNNER_TEMP/server.txt"
chromium_log="$RUNNER_TEMP/chromium.txt"
python3 -m http.server 8765 --bind 127.0.0.1 --directory .publish/Browser/wwwroot > "$server_log" 2>&1 &
server=$!
trap 'kill "$server"' EXIT
curl --silent --output /dev/null --retry 10 --retry-connrefused "$address"
page=$(timeout 180 chromium --headless --no-sandbox --enable-logging=stderr --virtual-time-budget=60000 \
    --dump-dom "$address" 2> "$chromium_log") || true

if grep -q "<canvas" <<< "$page" && grep -q "splash-close" <<< "$page" && ! grep -q "Uncaught" "$chromium_log"; then
    echo "The browser app started: the page holds a canvas and the splash screen is closed."
    exit 0
fi
echo "::error::The browser app did not start: no canvas, the splash screen is still open, or an uncaught error in Chromium's log."
echo "The page:"
echo "$page"
echo "Chromium's log:"
cat "$chromium_log"
echo "The web server's log:"
cat "$server_log"
exit 1
