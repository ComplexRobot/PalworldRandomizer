# Usage: python3 -B -W error .github/checks/platform-tests/mac_crashing_programs.py
# Switches off the PROGRAMS of macOS that crash on GitHub's Intel Macs with macOS 26 when they draw. macOS starts each
# of them again after longer and longer pauses.
# - iconservicesagent draws the icons for all other programs (actions/runner-images#14751). While macOS waits to start
#   it again, every program that asks for an icon waits too. Once it is switched off, macOS answers at once.
# - Spotlight crashes in the same function of Metal, by its crash reports. It takes the keyboard away from the front app
#   for a moment at each start, although it shows no window. A key press or a click of a test in that moment never
#   reaches the page.
# Fails when launchctl does not say within GONE_SECONDS that it no longer knows a program. The command that switches a
# program off can complain although the program is gone afterward, so its answer is only printed.
import os
import subprocess

from driver.clock import Clock
from driver.synchronizer import wait_until

PROGRAMS = ("com.apple.iconservices.iconservicesagent", "com.apple.Spotlight")
GONE_SECONDS = 10
COMMAND_SECONDS = 60

# The exit code of launchctl for a program that it does not know.
UNKNOWN_CODE = 113


# What launchctl answers to the command about the program, which belongs to the session of the user.
def ask(command: str, program: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["launchctl", command, f"gui/{os.getuid()}/{program}"], stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True, timeout=COMMAND_SECONDS)


# Whether the answer says that launchctl does not know the program. Any other failure of launchctl says nothing.
def is_unknown(answer: subprocess.CompletedProcess[str], program: str) -> bool:
    return answer.returncode == UNKNOWN_CODE and f'Could not find service "{program}"' in answer.stdout


# Switches the program off, and prints whether launchctl knew it before and what the command answered.
def switch_off(program: str) -> None:
    before = "did not know" if is_unknown(ask("print", program), program) else "knew"
    answer = ask("bootout", program)
    print(f"launchctl {before} {program}. bootout ended with {answer.returncode}: {answer.stdout.strip()}", flush=True)
    wait_until(Clock(), f"switch off {program}", f"launchctl without {program}", lambda: ask("print", program),
        lambda answer: is_unknown(answer, program), GONE_SECONDS)
    print(f"launchctl no longer knows {program}.", flush=True)


# Switches each of the programs off.
def main() -> None:
    for program in PROGRAMS:
        switch_off(program)


if __name__ == "__main__":
    main()
