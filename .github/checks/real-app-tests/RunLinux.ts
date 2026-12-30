// Usage: node RunLinux.ts <folder of the app> <folder that linux_tools.sh filled> <xfwm4 or Mutter>
// Runs the checks of the real app on Linux under the window manager, and fails when one of them fails each time.
import { chmodSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import Path from "node:path";
import { ReportPart } from "../test-report/ReportPart.ts";
import { DotNetChecks } from "./checks/DotNetChecks.ts";
import { FileChecks } from "./checks/FileChecks.ts";
import { LinuxChecks } from "./checks/LinuxChecks.ts";
import { RecoveryChecks } from "./checks/RecoveryChecks.ts";
import { SettingsChecks } from "./checks/SettingsChecks.ts";
import { StartChecks } from "./checks/StartChecks.ts";
import { WindowChecks } from "./checks/WindowChecks.ts";
import { CheckRunner } from "./driver/CheckRunner.ts";
import type { ICheck } from "./driver/ICheck.ts";
import { LinuxMachine } from "./linux/LinuxMachine.ts";

/** Every check but those of .NET. */
const _checks: readonly ICheck[] = [...RecoveryChecks, ...StartChecks, ...WindowChecks, ...FileChecks,
    ...SettingsChecks, ...LinuxChecks];

/**
 * The checks under each window manager. Both run every check that gets input. No window manager changes the others, so
 * each of those runs once, the long ones of .NET where fewer others run.
 */
const _parts: ReadonlyMap<string, readonly ICheck[]> = new Map([["xfwm4", _checks],
    ["Mutter", [...DotNetChecks, ..._checks.filter(check => check.Kind !== "Apart")]]]);

/** Runs the checks of the app with the native tools under the window manager. */
async function RunLinux(folder = "", tools = "", manager = ""): Promise<void> {
    if (manager !== "xfwm4" && manager !== "Mutter") {
        throw new Error(`No window manager is called "${manager}".`);
    }

    const program = Path.resolve(folder, "PalworldRandomizer");
    // An artifact of GitHub loses the right to run.
    chmodSync(program, 0o755);
    const sessions = mkdtempSync(Path.join(tmpdir(), "sessions-"));
    const machine = await LinuxMachine.Open({ Program: program, Tools: Path.resolve(tools),
        Sessions: sessions }, manager);

    try {
        const runner = new CheckRunner(machine, Path.resolve(tools, "files"));
        const results = await runner.Run(_parts.get(manager) ?? []);
        ReportPart({ Part: `Real app on Linux under ${manager}`, Checks: results, Starts: runner.StartCount,
            StartLimit: 40, RepeatedInputs: runner.RepeatedInputs });
    } finally {
        machine.Close();
    }
}

await RunLinux(...process.argv.slice(2));