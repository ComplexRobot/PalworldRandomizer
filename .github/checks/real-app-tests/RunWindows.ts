// Usage: node RunWindows.ts <folder of the app> <folder that tools.sh filled> <window, system, files, dotnet or start>
// Runs a part of the checks of the real app on Windows, and fails when one of them fails each time. All parts together
// would take a new machine of GitHub longer than the 60 seconds that a job may take.
import Path from "node:path";
import { ArchiveChecks } from "./checks/ArchiveChecks.ts";
import { DotNetChecks } from "./checks/DotNetChecks.ts";
import { FileChecks } from "./checks/FileChecks.ts";
import { PageChecks } from "./checks/PageChecks.ts";
import { RecoveryChecks } from "./checks/RecoveryChecks.ts";
import { SettingsChecks } from "./checks/SettingsChecks.ts";
import { StartChecks } from "./checks/StartChecks.ts";
import { WindowChecks } from "./checks/WindowChecks.ts";
import { WindowsChecks } from "./checks/WindowsChecks.ts";
import { GetsInput } from "./driver/GetsInput.ts";
import type { ICheck } from "./driver/ICheck.ts";
import { RunPart } from "./driver/RunPart.ts";
import { WindowsMachine } from "./windows/WindowsMachine.ts";

/**
 * The checks of .NET, the settings, the start and the page. Those with input run one after the other. Those without
 * input run side by side, except for the kind Alone. So those with input are one part, and the others are another.
 */
const _dividedChecks: readonly ICheck[] = [...DotNetChecks, ...SettingsChecks, ...StartChecks, ...PageChecks];

/** The checks of each part. */
const _parts: ReadonlyMap<string, readonly ICheck[]> = new Map([
    ["window", [...ArchiveChecks, ...WindowChecks]],
    ["system", WindowsChecks],
    ["files", [...RecoveryChecks, ...FileChecks]],
    ["dotnet", _dividedChecks.filter(check => !GetsInput(check))],
    ["start", _dividedChecks.filter(GetsInput)],
]);

/** Runs the checks of the part with the native tools. */
async function RunWindows(folder = "", tools = "", part = ""): Promise<void> {
    const checks = _parts.get(part);

    if (checks === undefined) {
        throw new Error(`No part of the checks is called "${part}".`);
    }

    const program = Path.resolve(folder, "PalworldRandomizer.exe");
    await RunPart(`Real app on Windows, ${part}`, () =>
        Promise.resolve(new WindowsMachine(program, Path.resolve(tools))), tools, checks);
}

await RunWindows(...process.argv.slice(2));