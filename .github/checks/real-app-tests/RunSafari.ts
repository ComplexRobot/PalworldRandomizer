// Usage: node RunSafari.ts <publication of the browser version> <folder with the native tools>
// Runs the checks in the real Safari, and fails when one of them fails each time.
import Path from "node:path";
import { ReportPart } from "../test-report/ReportPart.ts";
import { InWords } from "./driver/InWords.ts";
import { LateFailures } from "./driver/LateFailures.ts";
import { SafariFileChecks } from "./safari/SafariFileChecks.ts";
import { SafariMachine } from "./safari/SafariMachine.ts";
import { SafariPageChecks } from "./safari/SafariPageChecks.ts";
import { SafariRunner } from "./safari/SafariRunner.ts";

/** The most times that the checks load the app. */
const _pageLimit = 8;

/** Runs the checks on the publication with the native tools. */
async function RunSafari(publication = "", tools = ""): Promise<void> {
    const start = performance.now();
    const late = new LateFailures();
    late.Watch();
    const machine = await SafariMachine.Open({ Publication: Path.resolve(publication), Tools: Path.resolve(tools) });

    try {
        const runner = new SafariRunner(machine, Path.resolve(tools, "files"), late);
        const results = await runner.Run([...SafariFileChecks, ...SafariPageChecks]);
        console.log(`The checks and the start of Safari took ${String(Math.round(performance.now() - start))} ms.`);
        ReportPart({ Part: "Safari", Checks: [...results, ...late.Take()], Starts: runner.PageCount,
            StartLimit: _pageLimit, RepeatedInputs: runner.RepeatCount });
    } catch (error: unknown) {
        console.error(InWords(error));
        process.exitCode = 1;
    } finally {
        machine.Close();
    }
}

await RunSafari(...process.argv.slice(2));