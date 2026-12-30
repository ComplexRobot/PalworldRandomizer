// Usage: node RunLinux.ts <app> <folder that linux_tools.sh filled> <xfwm4 or Mutter>
// Runs the checks of the real app on Linux under the window manager, and fails when one of them fails each time.
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import Path from "node:path";
import { ReportPart } from "../test-report/ReportPart.ts";
import { StartChecks } from "./checks/StartChecks.ts";
import { CheckRunner } from "./driver/CheckRunner.ts";
import { LinuxMachine } from "./linux/LinuxMachine.ts";

/** Runs the checks of the app with the native tools under the window manager. */
async function RunLinux(program = "", tools = "", manager = ""): Promise<void> {
    if (manager !== "xfwm4" && manager !== "Mutter") {
        throw new Error(`No window manager is called "${manager}".`);
    }

    const sessions = mkdtempSync(Path.join(tmpdir(), "sessions-"));
    const machine = await LinuxMachine.Open({ Program: Path.resolve(program), Tools: Path.resolve(tools),
        Sessions: sessions }, manager);

    try {
        const runner = new CheckRunner(machine, Path.resolve(tools, "files"));
        const results = await runner.Run(StartChecks);
        ReportPart({ Part: `Real app on Linux under ${manager}`, Checks: results, Starts: runner.StartCount,
            StartLimit: 1, RepeatedInputs: 0 });
    } finally {
        machine.Close();
    }
}

await RunLinux(...process.argv.slice(2));