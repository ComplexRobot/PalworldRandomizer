// Usage: node RunSafari.ts <publication of the browser version> <folder that tools.sh got ready> <files or page>
// Runs a part of the checks in the real Safari, and fails when one of them fails each time. Both parts together would
// take a new Mac of GitHub longer than the 60 seconds that a job may take.
import Path from "node:path";
import { ReportRun } from "./driver/ReportRun.ts";
import type { ISafariCheck } from "./safari/ISafariCheck.ts";
import { SafariFileChecks } from "./safari/SafariFileChecks.ts";
import { SafariMachine } from "./safari/SafariMachine.ts";
import { SafariPageChecks } from "./safari/SafariPageChecks.ts";
import { SafariRunner } from "./safari/SafariRunner.ts";

/** The checks of each part, and the most times that their first tries load the app. */
const _parts: ReadonlyMap<string, Readonly<{ Checks: readonly ISafariCheck[]; LoadLimit: number }>> = new Map([
    ["files", { Checks: SafariFileChecks, LoadLimit: 3 }],
    ["page", { Checks: SafariPageChecks, LoadLimit: 5 }],
]);

/** Runs the checks of the part on the publication with the native tools. */
async function RunSafari(publication = "", tools = "", part = ""): Promise<void> {
    const chosen = _parts.get(part);

    if (chosen === undefined) {
        throw new Error(`No part of the checks is called "${part}".`);
    }

    await ReportRun(`Safari, ${part}`, {
        Checks: chosen.Checks,
        StartLimit: chosen.LoadLimit,
        Open: () => SafariMachine.Open({ Publication: Path.resolve(publication), Tools: Path.resolve(tools) }),
        RunnerOn: (machine, late) => new SafariRunner(machine, Path.resolve(tools, "files"), late),
    });
}

await RunSafari(...process.argv.slice(2));