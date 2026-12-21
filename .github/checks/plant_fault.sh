# Usage: bash .github/checks/plant_fault.sh <hidden-ui, early-exit, late-error or bad-state>
# Trial of #161 only: plants one fault in the Electron host for the start check to find. hidden-ui opens the window
# hidden, early-exit ends the app two seconds after the page loaded, late-error throws an error in the page three
# seconds after it started, and bad-state leaves out the app's first drawing, so the splash stays.
set -euo pipefail
main=PalworldRandomizer.DomRenderer/Electron/main.ts
page=PalworldRandomizer.DomRenderer/Electron/Page/host.ts
program=PalworldRandomizer.Electron/Program.cs

exit_later='    setTimeout(() => {\n        app.exit(0);\n    }, 2000);'
throw_later='    setTimeout(() => {\n        throw new Error("Late");\n    }, 3000);'

case "$1" in
    hidden-ui) sed -i 's/^        titleBarStyle: "hidden",$/        show: false,\n&/' "$main" ;;
    early-exit) sed -i "s/^    await window.loadFile(.*\$/&\n$exit_later/" "$main" ;;
    late-error) sed -i "s/^    bridge.Listen(apply);\$/&\n$throw_later/" "$page" ;;
    bad-state) sed -i '/link.Draw();/d' "$program" ;;
esac

git diff --exit-code --quiet && { echo "::error::No fault planted for $1."; exit 1; }
git diff
