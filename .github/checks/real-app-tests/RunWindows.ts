// Usage: node RunWindows.ts <app> <folder that windows_tools.sh filled>
// Runs the checks of the real app on Windows, and fails when one of them fails each time.
import Path from "node:path";
import { ReportPart } from "../test-report/ReportPart.ts";
import { StartChecks } from "./checks/StartChecks.ts";
import { CheckRunner } from "./driver/CheckRunner.ts";
import { WindowsMachine } from "./windows/WindowsMachine.ts";

/** Runs the checks of the app with the native tools. */
async function RunWindows(program = "", tools = ""): Promise<void> {
    const machine = new WindowsMachine(Path.resolve(program), Path.resolve(tools));

    try {
        const runner = new CheckRunner(machine, Path.resolve(tools, "files"));
        const results = await runner.Run(StartChecks);
        ReportPart({ Part: "Real app on Windows", Checks: results, Starts: runner.StartCount, StartLimit: 1,
            RepeatedInputs: 0 });
    } finally {
        machine.Close();
    }
}

await RunWindows(...process.argv.slice(2));