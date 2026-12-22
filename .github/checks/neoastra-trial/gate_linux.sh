# Usage: bash .github/checks/neoastra-trial/gate_linux.sh
# Starts the gate program on Ubuntu in four ways and prints how each ended: with AppArmor as the machine has it, with
# the restriction of user namespaces that a new Ubuntu 24.04 has, with a profile for the program as a package would
# install it, and with WebKit's sandbox off. Fails when no way but the first two shows the page.
set -uo pipefail
restriction=/proc/sys/kernel/apparmor_restrict_unprivileged_userns
. /etc/os-release
echo "$PRETTY_NAME, WebKitGTK $(dpkg-query -W -f '${Version}' libwebkitgtk-6.0-4), bubblewrap" \
    "$(dpkg-query -W -f '${Version}' bubblewrap)"
echo "RESTRICTION at the start: $(cat "$restriction")"
sudo aa-status 2> /dev/null | grep -iE 'bwrap|webkit|profiles are' || true
dotnet publish .github/checks/neoastra-trial/gate -c Release -r linux-x64 -o "$RUNNER_TEMP/gate" || exit 1
app="$RUNNER_TEMP/gate/Gate"
passed=0

# Starts the program with the environment of the arguments after the name and prints how it ended.
try() {
    local name=$1 status=0
    shift
    sudo dmesg --clear
    env "$@" timeout 60 xvfb-run -a dbus-run-session -- "$app" > "$RUNNER_TEMP/gate.txt" 2>&1 || status=$?
    echo "GATE $name: exit code $status"
    sed 's/^/    /' "$RUNNER_TEMP/gate.txt"
    sudo dmesg | grep -i apparmor | tail -n 4 | cut -c 1-300
    return "$status"
}

try "AppArmor as the machine has it" A=1
sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=1
try "with the restriction of user namespaces" A=1
printf 'abi <abi/4.0>,\ninclude <tunables/global>\n\nprofile palworld-randomizer "%s" flags=(unconfined) {\n    userns,\n}\n' \
    "$app" | sudo tee /etc/apparmor.d/palworld-randomizer
sudo apparmor_parser --replace /etc/apparmor.d/palworld-randomizer || exit 1
try "with a profile of its own" A=1 && passed=1
sudo apparmor_parser --remove /etc/apparmor.d/palworld-randomizer
try "with WebKit's sandbox off" WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS=1 && passed=1

if ((passed == 0)); then
    echo "::error::Gate: no way shows the page under the restriction of user namespaces."
    exit 1
fi
