# Usage: bash .github/checks/npm_licenses_cases.sh. Runs npm_licenses.sh once for each case below, undoes the case with
# git and keeps each run's log apart:
# - a package that the app needs, under CC-BY-3.0, which is not on the list, fails;
# - a package that the app needs and that names no license fails;
# - the same package as a tool passes;
# - a registry behind a port of this computer on which nothing listens passes with a warning;
# - a package that the registry does not have fails.
# A case prints each of its lines exactly once. Prints each run's log and each case that did not end as it must, and
# exits 1 when there was one. GitHub reads no annotation from the logs of the cases, so that the run shows no planted
# package as one of the project.
set -uo pipefail
cases_folder="$RUNNER_TEMP/npm-licenses-cases"
checked=npm_licenses.sh
source .github/checks/cases.sh
renderer=PalworldRandomizer.DomRenderer
planted=("$renderer/package.json" "$renderer/package-lock.json")
place="file=$renderer/package.json,title=License of an npm package"
list="which is not on the list in PalworldRandomizer.Tauri/deny.toml."
check=(bash .github/checks/npm_licenses.sh)
empty_cache="npm_config_cache=$cases_folder/cache"

# Adds the package that the arguments name to package.json and package-lock.json, as npm install takes them.
add_package() {
    npm install --prefix "$renderer" --package-lock-only --ignore-scripts --no-audit --no-fund --save-exact "$@"
}

echo "::stop-commands::npm-licenses-cases"
check_command=("${check[@]}")
add_package --save-prod spdx-exceptions@2.5.0
run_planted_case "Package under a license that is not on the list" fail planted \
    "::error $place::spdx-exceptions 2.5.0 has CC-BY-3.0, $list"
add_package --save-prod indexof@0.0.1
run_planted_case "Package without a license in its metadata" fail planted \
    "::error $place::indexof 0.0.1 has no license, $list"
add_package --save-dev indexof@0.0.1
run_planted_case "Tool without a license in its metadata" pass planted
check_command=(env "$empty_cache" npm_config_registry=http://127.0.0.1:9 npm_config_fetch_retries=0 "${check[@]}")
run_planted_case "Registry out of reach" pass clean \
    "::warning::A network fault kept this run from the npm packages. It judged no license of them."
check_command=(env "$empty_cache" "${check[@]}")
sed -i 's|/-/nanotar-|/-/missing-|' "$renderer/package-lock.json"
run_planted_case "Package that the registry does not have" fail planted \
    "::error::This run could not fetch the npm packages."
echo "::npm-licenses-cases::"

end_cases "cases of npm_licenses.sh" "Every case of npm_licenses.sh passed or failed as it must, with each line once."
