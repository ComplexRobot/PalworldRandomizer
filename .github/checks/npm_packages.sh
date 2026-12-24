# Sourced by npm_faults_cases.sh and npm_licenses_cases.sh, for how both plant a package.
renderer=PalworldRandomizer.DomRenderer
planted=("$renderer/package.json" "$renderer/package-lock.json")

# Adds the package that the arguments name to package.json and package-lock.json, as npm install takes them.
add_package() {
    npm install --prefix "$renderer" --package-lock-only --ignore-scripts --no-audit --no-fund --save-exact "$@"
}
