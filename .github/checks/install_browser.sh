# Usage: bash .github/checks/install_browser.sh <chromium, firefox or webkit>
# Installs the browser of Playwright without a window, after npm ci in the folder of the renderer. WebKit also needs the
# packages that webkit_packages.sh installs. A download can stand still, so each of three tries ends after two minutes.
# So the script takes up to 375 seconds, and the steps of tests.yml that call it need a time limit above that.
set -euo pipefail
source .github/checks/npm_folder.sh
engine="$1"
tries=3
limit=120
program="$renderer/node_modules/.bin/playwright-core"

for ((try = 1; try <= tries; try++)); do
    if timeout --kill-after=5 "$limit" "$program" install --only-shell "$engine"; then
        exit 0
    fi

    echo "::warning::Try $try of $tries to install $engine failed."
done

echo "::error::$engine could not be installed."
exit 1
