# Contract tests of how the job for Safari switches off the programs of macOS that crash, on a stand-in for launchctl,
# which runs on every system.
import subprocess
import unittest
from unittest import mock

import mac_crashing_programs
from driver.step_failure import StepFailure
from fakes.fake_clock import FakeClock
from mac_crashing_programs import PROGRAMS

PROGRAM = PROGRAMS[0]
KNOWN = (0, f"gui/501/{PROGRAM} = {{\n\tstate = spawn scheduled\n}}\n")


# What launchctl of GitHub's Intel Mac wrote once the program was gone.
def unknown(program: str) -> tuple[int, str]:
    return 113, f'Bad request.\nCould not find service "{program}" in domain for user gui: 501\n'


# The switch, which asks launchctl before it and after it.
class MacCrashingProgramsTests(unittest.TestCase):
    # Puts the stand-in, a clock without real time and the ID of the user in place, which Windows does not have.
    def setUp(self) -> None:
        self.commands: list[list[str]] = []

        for patch in (mock.patch("subprocess.run", self.run_command),
            mock.patch.object(mac_crashing_programs, "Clock", FakeClock),
            mock.patch("os.getuid", return_value=501, create=True)):
            patch.start()
            self.addCleanup(patch.stop)

    # Answers the command bootout with the one answer, and each command print with the next of the others, the last of
    # which stays.
    def answer(self, bootout: tuple[int, str], *prints: tuple[int, str]) -> None:
        self.bootout = bootout
        self.prints = list(prints)

    # The stand-in for launchctl.
    def run_command(self, command: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        self.commands.append(command)

        if command[1] == "bootout":
            return subprocess.CompletedProcess(command, *self.bootout)

        return subprocess.CompletedProcess(command, *(self.prints.pop(0) if len(self.prints) > 1 else self.prints[0]))

    # The program goes a moment after the command, which complains in the second case.
    def test_the_switch_passes_once_launchctl_does_not_know_the_program(self) -> None:
        for bootout in ((0, ""), (5, "Bad request.\n")):
            with self.subTest(bootout=bootout):
                self.answer(bootout, KNOWN, KNOWN, unknown(PROGRAM))
                self.commands.clear()
                mac_crashing_programs.switch_off(PROGRAM)
                self.assertEqual([["launchctl", command, f"gui/501/{PROGRAM}"]
                    for command in ("print", "bootout", "print", "print")], self.commands)

    # The job switches off each program, and the answer about one says nothing about the next.
    def test_each_program_is_switched_off(self) -> None:
        self.answer((0, ""), *(unknown(program) for program in PROGRAMS for _ in range(2)))
        mac_crashing_programs.main()
        self.assertEqual([["launchctl", "bootout", f"gui/501/{program}"] for program in PROGRAMS],
            [command for command in self.commands if command[1] == "bootout"])

    # A fault: launchctl still knows the program, although the command complained about nothing.
    def test_the_switch_fails_while_launchctl_knows_the_program(self) -> None:
        self.answer((0, ""), KNOWN)

        with self.assertRaisesRegex(StepFailure, f"switch off {PROGRAM}: .*state = spawn scheduled"):
            mac_crashing_programs.switch_off(PROGRAM)

    # Faults: launchctl fails without a word, with the exit code for another reason, or about another program. None of
    # them says that the program is gone.
    def test_another_failure_of_launchctl_is_no_success(self) -> None:
        for answer in ((1, ""), (113, "Bad request.\n"), unknown(PROGRAMS[1])):
            with self.subTest(answer=answer), self.assertRaises(StepFailure):
                self.answer((0, ""), KNOWN, answer)
                mac_crashing_programs.switch_off(PROGRAM)


if __name__ == "__main__":
    unittest.main()
