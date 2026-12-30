// Usage: node RunLinux.ts <folder of the app> <folder that tools.sh filled> <xfwm4, Mutter or dotnet>
// Runs a part of the checks of the real app on Linux, and fails when one of them fails each time. All parts together
// would take a new machine of GitHub longer than the 60 seconds that a job may take. The part dotnet takes about 70,
// because the app waits a minute for a page that hangs at the start.
import { chmodSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import Path from "node:path";
import { DotNetChecks } from "./checks/DotNetChecks.ts";
import { FileChecks } from "./checks/FileChecks.ts";
import { LinuxChecks } from "./checks/LinuxChecks.ts";
import { PageChecks } from "./checks/PageChecks.ts";
import { LongChecks, RecoveryChecks } from "./checks/RecoveryChecks.ts";
import { SettingsChecks } from "./checks/SettingsChecks.ts";
import { StartChecks } from "./checks/StartChecks.ts";
import { WindowChecks } from "./checks/WindowChecks.ts";
import type { ICheck } from "./driver/ICheck.ts";
import { RunPart } from "./driver/RunPart.ts";
import { LinuxMachine } from "./linux/LinuxMachine.ts";
import type { WindowManager } from "./linux/WindowManager.ts";

/** The checks beside those of .NET and the settings. */
const _checks: readonly ICheck[] = [...RecoveryChecks, ...StartChecks, ...WindowChecks, ...PageChecks, ...FileChecks,
    ...LinuxChecks];

/** Whether the check gets input, which a window manager can change. */
function HasInput(check: ICheck): boolean {
    return check.Kind !== "Apart";
}

/**
 * The checks of each part, with its window manager. Both window managers run every check that gets input. The others
 * run once.
 */
const _parts: ReadonlyMap<string, Readonly<{ Manager: WindowManager; Checks: readonly ICheck[] }>> = new Map([
    ["xfwm4", { Manager: "xfwm4", Checks: [..._checks, ...SettingsChecks.filter(HasInput)] }],
    ["Mutter", { Manager: "Mutter", Checks: [..._checks, ...SettingsChecks].filter(HasInput) }],
    ["dotnet", { Manager: "xfwm4", Checks: [...LongChecks, ...DotNetChecks,
        ...SettingsChecks.filter(check => !HasInput(check))] }],
]);

/** Runs the checks of the part with the native tools. */
async function RunLinux(folder = "", tools = "", part = ""): Promise<void> {
    const chosen = _parts.get(part);

    if (chosen === undefined) {
        throw new Error(`No part of the checks is called "${part}".`);
    }

    const program = Path.resolve(folder, "PalworldRandomizer");
    // An artifact of GitHub loses the right to run.
    chmodSync(program, 0o755);
    const sessions = mkdtempSync(Path.join(tmpdir(), "sessions-"));
    const paths = { Program: program, Tools: Path.resolve(tools), Sessions: sessions };
    await RunPart(`Real app on Linux, ${part}`, () => LinuxMachine.Open(paths, chosen.Manager), tools, chosen.Checks);
}

await RunLinux(...process.argv.slice(2));