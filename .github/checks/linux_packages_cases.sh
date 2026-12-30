# Usage: bash .github/checks/linux_packages_cases.sh, in the Linux package download job of tests.yml.
# Runs linux_packages.sh once for each case below on a list of three mirrors, with a sudo, a timeout and an apt-get of
# the cases' own. That timeout ends a download from a mirror that the case names as slow, as the real one ends it after
# its seconds. Prints each run's log and each case that did not end as it must, and exits 1 when there was one.
set -uo pipefail
cases_folder="$RUNNER_TEMP/linux-packages-cases"
checked=linux_packages.sh
rm -rf "$cases_folder"
source .github/checks/cases.sh
export MIRRORS="$cases_folder/mirrors.txt"
mkdir "$cases_folder/bin"
cat > "$cases_folder/bin/sudo" << 'END'
#!/usr/bin/env bash
# Runs the command as the user of the case.
exec "$@"
END
cat > "$cases_folder/bin/timeout" << 'END'
#!/usr/bin/env bash
# Fails as timeout does at its limit when SLOW holds the first mirror of the list and the command is SLOW_COMMAND.
# Runs the command otherwise.
if [ "$4" = "$SLOW_COMMAND" ] && grep -q -F -x -- "$(head -n 1 "$MIRRORS")" <<< "$SLOW"; then
    echo "Ended $4 from $(head -n 1 "$MIRRORS") after $2 seconds"
    exit 124
fi

exec "${@:3}"
END
cat > "$cases_folder/bin/apt-get" << 'END'
#!/usr/bin/env bash
# Prints its arguments and the first mirror of the list. Fails to find the package named missing.
echo "apt-get $* from $(head -n 1 "$MIRRORS")"

if [[ "$*" == *missing* ]]; then
    echo "E: Unable to locate package missing"
    exit 100
fi
END
chmod +x "$cases_folder/bin/"*
export PATH="$cases_folder/bin:$PATH"

# The packages that the script adds itself.
common="x11-utils xfwm4 xfconf python3-xlib gir1.2-atspi-2.0 at-spi2-core libgirepository-2.0-dev libcairo2-dev"
common+=" python3-dev"

# Runs the case named in the first argument, which must pass or fail as the second says and print each line after the
# fifth argument once. The third names the command that is slow, the fourth the slow mirrors, one on each line, and the
# fifth the package.
run_case() {
    local log status check_command=(bash .github/checks/linux_packages.sh "$MIRRORS" "$5" xwayland)
    printf '%s\n' azure archive security > "$MIRRORS"
    export SLOW_COMMAND="$3" SLOW="$4"
    judge_run "$1" "$2" "${@:6}"
}

run_case "A fast first mirror" pass "" "" mutter \
    "apt-get update from azure" \
    "apt-get install --yes --download-only $common mutter xwayland from azure" \
    "apt-get install --yes --no-download $common mutter xwayland from azure"

run_case "Given packages alone" pass "" "" --only \
    "apt-get install --yes --download-only --no-install-recommends xwayland from azure" \
    "apt-get install --yes --no-download --no-install-recommends xwayland from azure"

run_case "A first mirror that sends the packages slowly" pass install azure mutter \
    "Ended install from azure after 90 seconds" \
    "::warning::The packages did not arrive within 90 seconds, so the next mirror follows azure" \
    "apt-get install --yes --download-only $common mutter xwayland from archive" \
    "apt-get install --yes --no-download $common mutter xwayland from archive"

run_case "Two mirrors that send the package lists slowly" pass update $'azure\narchive' mutter \
    "Ended update from azure after 90 seconds" \
    "Ended update from archive after 90 seconds" \
    "apt-get install --yes --no-download $common mutter xwayland from security"

run_case "Slow mirrors only" fail install $'azure\narchive\nsecurity' mutter \
    "Ended install from security after 90 seconds" \
    "::error::The packages did not arrive within 90 seconds from the last mirror either: security"

run_case "A package that no mirror has" fail "" "" missing \
    "::error::The packages did not arrive within 90 seconds from the last mirror either: security"

end_cases "cases of linux_packages.sh" "Every case of linux_packages.sh installed the packages or failed as it must."
