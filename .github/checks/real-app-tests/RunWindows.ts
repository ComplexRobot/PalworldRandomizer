// Usage: node RunWindows.ts <app> <folder that windows_tools.sh filled> <input or apart>
// Runs the checks of the real app on Windows that need input, or those that run beside each other, and fails when one
// of them fails each time. All of them take a machine of GitHub longer than a job may take.
import Path from "node:path";
import { ReportPart } from "../test-report/ReportPart.ts";
import { AllChecks } from "./checks/AllChecks.ts";
import { WindowsChecks } from "./checks/WindowsChecks.ts";
import { CheckRunner } from "./driver/CheckRunner.ts";
import { WindowsMachine } from "./windows/WindowsMachine.ts";

/** Runs the checks of the app with the native tools. */
async function RunWindows(program = "", tools = "", part = ""): Promise<void> {
    if (part !== "input" && part !== "apart") {
        throw new Error(`No part of the checks is called "${part}".`);
    }

    const machine = new WindowsMachine(Path.resolve(program), Path.resolve(tools));

    try {
        const runner = new CheckRunner(machine, Path.resolve(tools, "files"));
        const results = await runner.Run([...AllChecks, ...WindowsChecks]
            .filter(check => check.Kind === "Apart" === (part === "apart")));
        ReportPart({ Part: `Real app on Windows, ${part}`, Checks: results, Starts: runner.StartCount, StartLimit: 40,
            RepeatedInputs: runner.RepeatedInputs });
    } finally {
        machine.Close();
    }
}

await RunWindows(...process.argv.slice(2));