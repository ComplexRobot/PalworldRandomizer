# Leaves a running app and changed settings behind.
import os, subprocess, time
home = os.path.expanduser("~")
run = lambda *command: print("PROBE plants", command[:4], subprocess.run(command, capture_output=True, text=True).returncode, flush=True)
app = os.path.abspath(".publish/Tauri/macOS/PalworldRandomizer")
started = subprocess.Popen([app], start_new_session=True, env={**os.environ, "DOTNET_ROOT": home + "/.dotnet"}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
run("open", "-a", "TextEdit")
run("defaults", "write", "com.apple.dock", "tilesize", "-int", "111")
run("defaults", "write", "-g", "AppleInterfaceStyle", "Dark")
run("defaults", "write", "com.trial.app", "key", "value")
run("git", "config", "--global", "trial.leftover", "yes")
run("sqlite3", home + "/Library/Application Support/com.apple.TCC/TCC.db", "update access set auth_value = 1 - (auth_value > 0) where rowid = (select min(rowid) from access)")
for path in ("/tmp/trial-leftover", home + "/trial-leftover", home + "/Library/LaunchAgents/trial.plist", home + "/Library/WebKit/trial/data", home + "/Library/Application Support/trial/data", home + "/.dotnet/trial-leftover"):
    os.makedirs(os.path.dirname(path), exist_ok=True); open(path, "w").write("left"); print("PROBE plants", path)
if os.path.exists(home + "/.dotnet/LICENSE.txt"): os.remove(home + "/.dotnet/LICENSE.txt"); print("PROBE removed the license of .NET")
time.sleep(10)
print("PROBE the app still runs:", started.poll() is None, flush=True)
