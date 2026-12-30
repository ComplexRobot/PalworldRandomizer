// Usage: node RunWindows.ts <folder of the app> <folder that windows_tools.sh filled> <window, files or dotnet>
// Runs a part of the checks of the real app on Windows, and fails when one of them fails each time. All parts together
// would take a new machine of GitHub longer than the 60 seconds that a job may take.
import Path from "node:path";
import { ReportPart } from "../test-report/ReportPart.ts";
import { DotNetChecks } from "./checks/DotNetChecks.ts";
import { FileChecks } from "./checks/FileChecks.ts";
import { RecoveryChecks } from "./checks/RecoveryChecks.ts";
import { SettingsChecks } from "./checks/SettingsChecks.ts";
import { StartChecks } from "./checks/StartChecks.ts";
import { WindowChecks } from "./checks/WindowChecks.ts";
import { WindowsChecks } from "./checks/WindowsChecks.ts";
import { CheckRunner } from "./driver/CheckRunner.ts";
import type { ICheck } from "./driver/ICheck.ts";
import { WindowsMachine } from "./windows/WindowsMachine.ts";

/** The checks of each part, which take about the same time. */
const _parts: ReadonlyMap<string, readonly ICheck[]> = new Map([
    ["window", [...StartChecks, ...WindowChecks, ...WindowsChecks.filter(check => check.Kind !== "Apart")]],
    ["files", [...RecoveryChecks, ...FileChecks, ...SettingsChecks]],
    ["dotnet", [...DotNetChecks, ...WindowsChecks.filter(check => check.Kind === "Apart")]],
]);

/** Runs the checks of the part with the native tools. */
async function RunWindows(folder = "", tools = "", part = ""): Promise<void> {
    const checks = _parts.get(part);

    if (checks === undefined) {
        throw new Error(`No part of the checks is called "${part}".`);
    }

    const machine = new WindowsMachine(Path.resolve(folder, "PalworldRandomizer.exe"), Path.resolve(tools));

    try {
        const runner = new CheckRunner(machine, Path.resolve(tools, "files"));
        const results = await runner.Run(checks);
        ReportPart({ Part: `Real app on Windows, ${part}`, Checks: results, Starts: runner.StartCount, StartLimit: 40,
            RepeatedInputs: runner.RepeatedInputs });
    } finally {
        machine.Close();
    }
}

await RunWindows(...process.argv.slice(2));