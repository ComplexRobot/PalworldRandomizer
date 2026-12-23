# Stand-in for the Mac tests in a trial that never lands.
import json, os, subprocess, sys, time
plan = json.load(open("trial-plan.json"))
name = {"desktop": "Desktop driver steps", "platform": "Check the browser publication"}[sys.argv[2]]
with open(os.path.join(os.environ["RUNNER_TEMP"], "system-checks.txt"), "a") as notes:
    print(f"started\t{name}", file=notes, flush=True)
    if sys.argv[2] == "desktop":
        time.sleep(plan["seconds"])
        failed = plan["fail"]
    else:
        failed = subprocess.run(["bash", ".github/checks/browser_publication.sh", "verify"]).returncode
    print(f"{'failed' if failed else 'passed'}\t{name}", file=notes, flush=True)
print("Names that look like a token:", [key for key in os.environ if "TOKEN" in key])
sys.exit(1 if failed else 0)
