// Usage: node RunSafari.ts <publication of the browser version> <folder that mac_tools.sh filled> <Files or Page>
// Runs one group of the checks in the real Safari, and fails when one of them fails each time.
import Path from "node:path";
import { ReportPart } from "../test-report/ReportPart.ts";
import type { ISafariCheck } from "./safari/ISafariCheck.ts";
import { SafariFileChecks } from "./safari/SafariFileChecks.ts";
import { SafariMachine } from "./safari/SafariMachine.ts";
import { SafariPageChecks } from "./safari/SafariPageChecks.ts";
import { SafariRunner } from "./safari/SafariRunner.ts";

/** The checks of each group with the number of times that they load the app. */
const _groups: Readonly<Record<string, Readonly<{ Checks: readonly ISafariCheck[]; PageLimit: number }>>> = {
    Files: { Checks: SafariFileChecks, PageLimit: 3 },
    Page: { Checks: SafariPageChecks, PageLimit: 5 },
};

/** Runs the group of the checks on the publication with the native tools. */
async function RunSafari(publication = "", tools = "", name = ""): Promise<void> {
    const group = _groups[name];

    if (group === undefined) {
        throw new Error(`No group of checks is called "${name}".`);
    }

    const start = performance.now();
    const machine = await SafariMachine.Open({ Publication: Path.resolve(publication), Tools: Path.resolve(tools) });
    console.log(`Safari opened in ${String(Math.round(performance.now() - start))} ms.`);

    try {
        const runner = new SafariRunner(machine, Path.resolve(tools, "files"));
        const results = await runner.Run(group.Checks);
        console.log(`The checks and the start of Safari took ${String(Math.round(performance.now() - start))} ms.`);
        ReportPart({ Part: `Safari, ${name}`, Checks: results, Starts: runner.PageCount, StartLimit: group.PageLimit,
            RepeatedInputs: runner.RepeatCount });
    } finally {
        machine.Close();
    }
}

await RunSafari(...process.argv.slice(2));