# Usage: bash .github/checks/wails-trial/sandbox.sh
# Starts the Wails host on this Ubuntu with the system's own AppArmor setting, and then with the setting that Ubuntu
# ships, each way around it: WebKit's sandbox switched off, the build with GTK 3 and an AppArmor profile as a package
# would install it. Prints a line RESULT for each. Fails when no way starts the host.
set -uo pipefail
setting=kernel.apparmor_restrict_unprivileged_userns
session="bash .github/checks/platform-tests/linux_session.sh xfwm4"
gtk4=.publish/Wails/inside/PalworldRandomizer
works=0

# Starts the executable in the second argument, with the environment after it, and prints how it went.
try() {
    local name=$1 executable=$2 output
    shift 2

    if output=$(env "$@" $session bash .github/checks/desktop_start.sh Linux "$executable" 2>&1); then
        echo "RESULT $name: starts"
        grep UIShown <<< "$output"
        works=$((works + 1))
    else
        echo "RESULT $name: does not start"
        grep -aE '::error|exit code' <<< "$output"
        echo "The output of the host:"
        sed -n '1,25p' "$RUNNER_TEMP/desktop-start/output.txt"
    fi
}

grep PRETTY_NAME /etc/os-release
echo "WebKitGTK: $(dpkg-query -W libwebkitgtk-6.0-4 libwebkit2gtk-4.1-0 libgtk-4-1 bubblewrap | tr '\n\t' ', ')"
echo "Package of the bwrap profile: $(dpkg -S /etc/apparmor.d/bwrap-userns-restrict 2>&1)"
echo "Profiles that name bwrap: $(grep -rl bwrap /etc/apparmor.d 2> /dev/null | tr '\n' ' ')"
sudo sysctl "$setting"
try "GTK 4, setting of the runner" "$gtk4"
sudo sysctl -w "$setting=1"
# As on a desktop, where no profile of the runner's image lets bwrap through.
try "GTK 4, restricted" "$gtk4"
sudo dmesg | grep -i 'apparmor.*userns\|apparmor.*bwrap' | tail -n 5
try "GTK 4, restricted, sandbox off" "$gtk4" WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS=1
try "GTK 4, restricted, sandbox off by the host itself" "$gtk4" TRIAL_SANDBOX=off
try "GTK 3, restricted" .publish/Wails/gtk3/PalworldRandomizer
try "Photino, restricted" .publish/Photino/inside/PalworldRandomizer.Photino
sudo tee /etc/apparmor.d/palworld-randomizer > /dev/null << PROFILE
abi <abi/4.0>,
include <tunables/global>
profile palworld-randomizer $PWD/$gtk4 flags=(unconfined) {
  userns,
}
PROFILE
sudo apparmor_parser --replace /etc/apparmor.d/palworld-randomizer
echo "apparmor_parser ended with $?"
try "GTK 4, restricted, with a profile" "$gtk4"
echo "$works starts worked."
((works > 0))
