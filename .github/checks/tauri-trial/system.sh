# Usage: bash .github/checks/tauri-trial/system.sh
# Prints the versions that the hosts meet on this Linux and the setting of AppArmor for user namespaces, unchanged.
set -uo pipefail
grep PRETTY_NAME /etc/os-release
ldd --version | sed -n 1p
dpkg-query --show libwebkit2gtk-4.1-0 xfwm4 mutter
sysctl kernel.apparmor_restrict_unprivileged_userns

for program in .publish/Tauri/inside/PalworldRandomizer .publish/Tauri/inside/PalworldRandomizer.AppProcess \
    .publish/Photino/inside/PalworldRandomizer.Photino; do
    echo "$program asks for at most $(objdump -T "$program" | grep -o 'GLIBC_[0-9.]*' | sort -Vu | tail -n 1)"
done

echo "Libraries of the Tauri host:"
objdump -p .publish/Tauri/inside/PalworldRandomizer | grep NEEDED
