// Usage: node RunMac.ts <app> <folder that mac_tools.sh filled>
// Runs the checks of the real app on macOS, and fails when one of them fails each time.
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import Path from "node:path";
import { ReportPart } from "../test-report/ReportPart.ts";
import { StartChecks } from "./checks/StartChecks.ts";
import { CheckRunner } from "./driver/CheckRunner.ts";
import { MacChecks } from "./mac/MacChecks.ts";
import { MacMachine } from "./mac/MacMachine.ts";

/** How often the app starts for the checks. */
const _startLimit = 4;

/** Runs the checks of the app with the native tools. */
async function RunMac(program = "", tools = ""): Promise<void> {
    const machine = new MacMachine({ Program: Path.resolve(program), Tools: Path.resolve(tools),
        Sockets: mkdtempSync(Path.join(tmpdir(), "s-")) });

    try {
        const runner = new CheckRunner(machine, Path.resolve(tools, "files"));
        const results = await runner.Run([...StartChecks, ...MacChecks]);
        ReportPart({ Part: "Real app on macOS", Checks: results, Starts: runner.StartCount, StartLimit: _startLimit,
            RepeatedInputs: 0 });
    } finally {
        machine.Close();
    }
}

await RunMac(...process.argv.slice(2));