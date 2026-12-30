# Usage: bash .github/checks/webkit_packages.sh
# Installs the packages of Ubuntu that the WebKit of Playwright needs and the runner lacks, after npm ci in the folder
# of the renderer. Chromium and Firefox find what they need on the runner. The steps of tests.yml that call it need the
# time limit of linux_packages.sh.
set -euo pipefail
source .github/checks/npm_folder.sh

# Playwright lists the packages that the runner lacks, one on each line, and then exits with 1.
mapfile -t packages < <({ "$renderer/node_modules/.bin/playwright-core" install-deps --dry-run webkit || true; } \
    | sed -n 's/^  \([^ ]*\)$/\1/p')

if ((${#packages[@]} == 0)); then
    echo "::error::Playwright named no package that WebKit needs."
    exit 1
fi

bash .github/checks/linux_packages.sh /etc/apt/apt-mirrors.txt --only "${packages[@]}"
