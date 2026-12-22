# Usage: python3 -B reopen.py <executable>. Trial: opens the app again after a close or a kill, many times, with a web
# view folder that every start shares and with one that no other browser process uses.
import os, subprocess, sys, tempfile, time
import psutil
import ctypes
from ctypes import wintypes
user32 = ctypes.windll.user32
ENUM = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

def close(pid):
    def each(handle, _):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(handle, ctypes.byref(owner))
        if owner.value == pid and user32.IsWindowVisible(handle):
            user32.PostMessageW(handle, 0x10, 0, 0)
        return True
    user32.EnumWindows(ENUM(each), 0)

def views():
    out = []
    for p in psutil.process_iter(["name", "cmdline", "ppid"]):
        if p.info["name"] == "msedgewebview2.exe" and "Palworld" in " ".join(p.info["cmdline"] or []):
            line = " ".join(p.info["cmdline"])
            out.append((p.pid, next((w for w in line.split() if w.startswith("--type=")), "browser")))
    return out

def start(shared):
    f = tempfile.TemporaryFile()
    p = subprocess.Popen([os.path.abspath(sys.argv[1])], stdout=f, stderr=subprocess.STDOUT,
        env=dict(os.environ, TRIAL_SHARED=shared))
    t = time.time()
    while time.time() - t < 12:
        f.seek(0)
        text = f.read().decode(errors="replace")
        if "UIShown" in text:
            return p, time.time() - t, text
        time.sleep(0.02)
    return p, None, text

for shared in ("1", "0"):
    for how in ("close", "kill"):
        for delay in (0, 0.05, 0.1, 0.2, 0.4, 0.8):
            row = []
            for n in range(5):
                a, first, _ = start(shared)
                time.sleep(0.3)
                (close(a.pid) if how == "close" else a.kill())
                a.wait(10)
                time.sleep(delay)
                before = len(views())
                b, second, text = start(shared)
                time.sleep(2)
                renderers = sum(kind == "--type=renderer" for _, kind in views())
                row.append("no-page" if second is None else "lost-page" if renderers == 0 else f"ok {second*1000:.0f}")
                row[-1] += f" (left {before})"
                b.kill(); b.wait(10)
                deadline = time.time() + 15
                while views() and time.time() < deadline:
                    time.sleep(0.1)
            print(f"shared={shared} {how} delay={delay}: {row}", flush=True)
base = os.path.join(os.environ["LOCALAPPDATA"], "Palworld-Randomizer", "WebView")
print(os.listdir(base))
