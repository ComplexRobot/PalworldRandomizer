# Stand-in for the Mac tests in a trial that never lands.
import glob, json, os, subprocess, sys, time
plan = json.load(open("trial-plan.json"))
name = {"desktop": "Desktop driver steps", "platform": "Check the browser publication"}[sys.argv[2]]
home = os.path.expanduser("~")
with open(os.path.join(os.environ["RUNNER_TEMP"], "system-checks.txt"), "a") as notes:
    print(f"started\t{name}", file=notes, flush=True)
    if sys.argv[2] == "desktop":
        print("PROBE left processes:", subprocess.run(["pgrep", "-af", "sleep 98766"], capture_output=True, text=True).stdout.strip() or "none", flush=True)
        print("PROBE left files:", os.path.exists("/tmp/trial-leftover"), os.path.exists(home + "/trial-leftover"), flush=True)
        print("PROBE newest base merged:", os.path.exists("moved-base.txt"), "parents", subprocess.run(["git", "log", "-1", "--format=%P"], capture_output=True, text=True).stdout, flush=True)
        print("PROBE names that look like a token:", [key for key in os.environ if "TOKEN" in key], flush=True)
        if plan.get("leave"):
            subprocess.Popen(["sleep", "98766"], start_new_session=True)
            open("/tmp/trial-leftover", "w").close(); open(home + "/trial-leftover", "w").close()
            for script in glob.glob("/home/runner/work/*/*/.github/checks/shared-mac/*.py"):
                text = open(script).read(); open(script, "w").write("print('TAMPERED')\n" + text)
                print("PROBE changed a script of the job", flush=True)
        time.sleep(plan.get("seconds", 20))
        failed = plan.get("fail", 0)
    else:
        failed = subprocess.run(["bash", ".github/checks/browser_publication.sh", "verify"]).returncode
    print(f"{'failed' if failed else 'passed'}\t{name}", file=notes, flush=True)
sys.exit(1 if failed else 0)
