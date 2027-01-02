# Usage: bash .github/checks/install_browser.sh <chromium, firefox or webkit> [option of Playwright]
# Installs the browser of Playwright after npm ci in the folder of the renderer, by default without a window. With
# --no-shell, installs the whole Chromium and not the small one without a window. WebKit also needs the packages that
# webkit_packages.sh installs. A download can stand still, so each of three tries ends after two minutes. So the
# script takes up to 375 seconds, and the steps of tests.yml that call it need a time limit above that.
set -euo pipefail
source .github/checks/npm_folder.sh
engine="$1"
shell_option="${2:---only-shell}"
tries=3
limit=120
program="$renderer/node_modules/.bin/playwright-core"

for ((try = 1; try <= tries; try++)); do
    if timeout --kill-after=5 "$limit" "$program" install "$shell_option" "$engine"; then
        exit 0
    fi

    echo "::warning::Try $try of $tries to install $engine failed."
done

echo "::error::$engine could not be installed."
exit 1
