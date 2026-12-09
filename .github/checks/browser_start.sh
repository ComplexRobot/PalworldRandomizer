# Serves the published browser app from .publish/Browser/wwwroot on 127.0.0.1 and opens it in headless
# Chromium, which it drives over the DevTools protocol on a pipe. Asks the page once a second whether it
# holds a canvas and its splash screen is closed, which the app does once it runs, and passes as soon as it
# does. Fails when Chromium reports an uncaught error or 60 seconds pass first, and then prints the page,
# Chromium's log with the console messages and the web server's log. Stops Chromium and the server either way.
set -euo pipefail
address="http://127.0.0.1:8765/"
limit=60
server_log="$RUNNER_TEMP/server.txt"
chromium_log="$RUNNER_TEMP/chromium.txt"
to_chromium="$RUNNER_TEMP/to-chromium"
from_chromium="$RUNNER_TEMP/from-chromium"
python3 -m http.server 8765 --bind 127.0.0.1 --directory .publish/Browser/wwwroot > "$server_log" 2>&1 &
server=$!
trap 'kill "$server"' EXIT
curl --silent --output /dev/null --retry 10 --retry-connrefused "$address"
rm -f "$to_chromium" "$from_chromium"
mkfifo "$to_chromium" "$from_chromium"
chromium --headless --no-sandbox --enable-logging=stderr --remote-debugging-pipe \
    3< "$to_chromium" 4> "$from_chromium" 2> "$chromium_log" &
chromium=$!
trap 'kill "$server" "$chromium" 2> /dev/null' EXIT
trap '' PIPE
exec 5> "$to_chromium" 6< "$from_chromium"
deadline=$((SECONDS + limit))
id=0
reply=""
uncaught=false

# Sends one DevTools command and reads Chromium's messages until its reply, which it keeps in reply. Notes an
# uncaught error among them. Returns 1 when Chromium is gone or the limit passes first.
send() {
    id=$((id + 1))
    printf '{"id":%s,%s}\0' "$id" "$1" >&5 || return 1

    while ((SECONDS < deadline)) && read -r -d '' -t $((deadline - SECONDS)) message <&6; do
        if [[ $message == *'"method":"Runtime.exceptionThrown"'* ]]; then
            uncaught=true
        fi

        if [[ $message == "{\"id\":$id,"* ]]; then
            reply=$message
            return 0
        fi
    done
    return 1
}

started="document.querySelector('canvas') !== null && document.querySelector('.splash-close') !== null"
page="document.documentElement.outerHTML"

session=""

if send '"method":"Target.createTarget","params":{"url":"about:blank"}' &&
    target=$(grep -o '"targetId":"[^"]*"' <<< "$reply") &&
    send "\"method\":\"Target.attachToTarget\",\"params\":{$target,\"flatten\":true}" &&
    session=$(grep -o '"sessionId":"[^"]*"' <<< "$reply") &&
    send "$session,\"method\":\"Runtime.enable\"" &&
    send "$session,\"method\":\"Page.navigate\",\"params\":{\"url\":\"$address\"}"; then
    while ! $uncaught && send "$session,\"method\":\"Runtime.evaluate\",\"params\":{\"expression\":\"$started\"}"; do
        if [[ $reply == *'"value":true'* ]] && ! $uncaught && ! grep -q "Uncaught" "$chromium_log"; then
            echo "The browser app started: the page holds a canvas and the splash screen is closed."
            exit 0
        fi
        sleep 1
    done
fi
echo "::error::The browser app did not start: Chromium reported an uncaught error, or after $limit seconds the page" \
    "still held no canvas or an open splash screen."
echo "The page:"
deadline=$((SECONDS + 5))
reply=""

if [ -n "$session" ] && send "$session,\"method\":\"Runtime.evaluate\",\"params\":{\"expression\":\"$page\"}"; then
    python3 -c 'import json, sys; print(json.loads(sys.argv[1])["result"]["result"]["value"])' "$reply" || true
fi
echo "Chromium's log:"
cat "$chromium_log"
echo "The web server's log:"
cat "$server_log"
exit 1
