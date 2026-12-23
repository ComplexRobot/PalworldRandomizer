# Prints what a pull request could have left on this Mac, and fails on each planted leftover.
import glob, hashlib, os, subprocess, sys
home = os.path.expanduser("~")
def out(*command): return subprocess.run(command, capture_output=True, text=True).stdout.strip()
def sha(text): return hashlib.sha256(text.encode()).hexdigest()[:12]
grants = "select service, client, client_type, auth_value from access order by 1, 2, 3"
print("PROBE tilesize:", out("defaults", "read", "com.apple.dock", "tilesize") or "default")
print("PROBE style:", out("defaults", "read", "-g", "AppleInterfaceStyle") or "light")
for path in (home + "/Library/Application Support/com.apple.TCC/TCC.db", "/Library/Application Support/com.apple.TCC/TCC.db"):
    print("PROBE grants:", sha(out("sudo", "sqlite3", path, grants)))
print("PROBE .NET files:", sum(len(names) for _, _, names in os.walk(home + "/.dotnet")), "license", os.path.exists(home + "/.dotnet/LICENSE.txt"))
print("PROBE preferences:", len(os.listdir(home + "/Library/Preferences")), "WebKit", sorted(os.listdir(home + "/Library/WebKit")) if os.path.isdir(home + "/Library/WebKit") else None)
apps = [line for line in out("ps", "-axo", "pid=,command=").splitlines() if "PalworldRandomizer" in line and "TextEdit" not in line and "/PalworldRandomizer/PalworldRandomizer" not in line or "TextEdit.app" in line]
print("PROBE apps:", apps)
left = [path for path in ("/tmp/trial-leftover", home + "/trial-leftover", home + "/Library/LaunchAgents/trial.plist", home + "/Library/WebKit/trial", home + "/Library/Application Support/trial", home + "/.dotnet/trial-leftover") if os.path.exists(path)]
print("PROBE left files:", sorted(set(left)))
print("PROBE git:", out("git", "config", "--global", "trial.leftover") or "none", "defaults:", out("defaults", "read", "com.trial.app") or "none")
bad = bool(left or [line for line in apps if "TextEdit.app" in line or ".publish" in line]) or out("defaults", "read", "com.apple.dock", "tilesize") == "111" or out("git", "config", "--global", "trial.leftover")
print("PROBE verdict:", "SOMETHING IS LEFT" if bad else "nothing is left", flush=True)
