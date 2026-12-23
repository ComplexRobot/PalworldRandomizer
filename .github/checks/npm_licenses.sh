# Usage: bash .github/checks/npm_licenses.sh
# Fails on each npm package that a user gets under a license that is not on the list in
# PalworldRandomizer.Tauri/deny.toml, and names it in an error annotation with its version and license.
#
# A user gets the packages that the dependencies in PalworldRandomizer.DomRenderer/package.json need, themselves or
# through another package. The devDependencies only build and test the app and are not judged.
#
# licensee reads the license from the package.json of each package. NpmLicenses.json names the packages that pass under
# another license, each in one version: a font under the SIL Open Font License, which the Free Software Foundation calls
# free and harmless for fonts. The app ships it as a file of its own and links no code with it.
#
# npx fetches licensee and the packages that it needs in the versions of the day that --before names.
set -euo pipefail
source .github/checks/library_licenses.sh
renderer=PalworldRandomizer.DomRenderer
settings="$renderer/.licensee.json"
report="$RUNNER_TEMP/npm-licenses.json"
licensee=(npx --yes --before=2026-12-22 --package=licensee@13.0.0 -- licensee)

fetch "the npm packages" npm ci --prefix "$renderer" --ignore-scripts --no-audit --no-fund
fetch "the tool that judges the npm packages" "${licensee[@]}" --version

trap 'rm -f "$settings"' EXIT
jq --argjson allowed "$(allowed_licenses)" '{licenses: {spdx: $allowed}, packages: map({(.Id): .Version}) | add}' \
    .github/checks/NpmLicenses.json > "$settings"
(cd "$renderer" && "${licensee[@]}" --production --ndjson) > "$report" || true

if [[ ! -s "$report" ]]; then
    echo "::error::licensee judged no package."
    exit 1
fi

jq -r '"\(.name) \(.version): \(.license // "no license")"' "$report"
jq -r 'select(.approved | not) | "\(.name) \(.version) has \(.license // "no license")"' "$report" |
    refuse "an npm package" "$renderer/package.json"
echo "Each of the $(jq -s length "$report") npm packages that a user gets has a license on the list or is allowed by" \
    "name."
