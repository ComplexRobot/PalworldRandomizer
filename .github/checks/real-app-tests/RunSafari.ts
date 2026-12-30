// Usage: node RunSafari.ts <publication of the browser version> <folder that tools.sh got ready>
// Runs the checks in the real Safari, and fails when one of them fails each time.
import Path from "node:path";
import { ReportRun } from "./driver/ReportRun.ts";
import { SafariFileChecks } from "./safari/SafariFileChecks.ts";
import { SafariMachine } from "./safari/SafariMachine.ts";
import { SafariPageChecks } from "./safari/SafariPageChecks.ts";
import { SafariRunner } from "./safari/SafariRunner.ts";

/** The most times that the first tries of the checks load the app. */
const _loadLimit = 8;

/** Runs the checks on the publication with the native tools. */
async function RunSafari(publication = "", tools = ""): Promise<void> {
    let machine: SafariMachine | null = null;
    await ReportRun("Safari", async late => {
        machine = await SafariMachine.Open({ Publication: Path.resolve(publication), Tools: Path.resolve(tools) });
        const runner = new SafariRunner(machine, Path.resolve(tools, "files"), late);
        const results = await runner.Run([...SafariFileChecks, ...SafariPageChecks]);
        return { Checks: results, Starts: runner.LoadCount, StartLimit: _loadLimit,
            RepeatedInputs: runner.RepeatedInputs };
    }, () => {
        machine?.Close();
    });
}

await RunSafari(...process.argv.slice(2));