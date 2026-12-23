# Usage: bash .github/checks/npm_faults_cases.sh. Runs npm_faults.sh once for each case below, undoes the case with git
# and keeps each run's log apart:
# - a package with a known fault, planted in package.json and package-lock.json, passes with a warning;
# - a registry behind a port of this computer on which nothing listens passes with a warning too;
# - a registry address that does not exist fails.
# A case prints each of its lines exactly once. Prints each run's log and each case that did not end as it must, and
# exits 1 when there was one. GitHub reads no annotation from the logs of the cases, so that the run shows no planted
# fault as one of the project.
set -uo pipefail
cases_folder="$RUNNER_TEMP/npm-faults-cases"
checked=npm_faults.sh
source .github/checks/cases.sh
renderer=PalworldRandomizer.DomRenderer
planted=("$renderer/package.json" "$renderer/package-lock.json")
place="file=$renderer/package-lock.json,title=Known fault in an npm package"
fault="Growl before 1.10.0 vulnerable to Command Injection (in <1.10.0)"

echo "::stop-commands::npm-faults-cases"
check_command=(bash .github/checks/npm_faults.sh)
npm install --prefix "$renderer" --package-lock-only --ignore-scripts --no-audit --no-fund --save-exact growl@1.9.0
run_planted_case "Package with a known fault" pass planted \
    "::warning $place::growl 1.9.0, critical: $fault. https://github.com/advisories/GHSA-qh2h-chj9-jffq" \
    "npm audit compared the packages with the known faults."
check_command=(env npm_config_registry=http://127.0.0.1:9 bash .github/checks/npm_faults.sh)
run_planted_case "Registry out of reach" pass clean \
    "::warning::A network fault kept npm audit from the known faults. This run compared no npm package with them."
check_command=(env npm_config_registry=https://registry.npmjs.org/missing bash .github/checks/npm_faults.sh)
run_planted_case "Registry address that does not exist" fail clean \
    "::error::npm audit could not compare the packages with the known faults."
echo "::npm-faults-cases::"

end_cases "cases of npm_faults.sh" "Every case of npm_faults.sh passed or failed as it must, with each line once."
