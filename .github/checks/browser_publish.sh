# Usage: bash .github/checks/browser_publish.sh, in the checkout to publish
# Publishes the browser app into .publish/Browser. Leaves out the lint of the TypeScript files, because the job
# typescript-lint of tests.yml lints them.
set -euo pipefail
LintScripts=false dotnet publish PalworldRandomizer.Browser/PalworldRandomizer.Browser.csproj -c Release
