// Usage: node RunTests.ts [--details] <chromium, firefox or webkit> <page> <pictures> [<text>]
// Runs the interface tests in the engine, on the page that BuildPage.ts made in the folder <page>. Leaves out what the
// tests see of small details, such as a look or a place, unless the option --details asks for them. A detail that
// differs then fails its test. With a text, runs only the tests with the text in their names. A failed test runs again
// alone. Prints each failed try at once, and saves a picture of its page in the folder <pictures> when the page still
// answers. Stops at the deadline of test-report, reports what it has, and fails as ReportPart.ts says.
import { MillisecondsPerSecond } from "../../../PalworldRandomizer.DomRenderer/Renderer/MillisecondsPerSecond.ts";
import { type BrowserName, BrowserNames } from "../host-questions/BrowserName.ts";
import { LoadPackage } from "../host-questions/LoadPackage.ts";
import { Within } from "../host-questions/Within.ts";
import { BeforeDeadline, UnfinishedTry } from "../test-report/Deadline.ts";
import { ReportPart } from "../test-report/ReportPart.ts";
import { TakeDetailsOption } from "../test-report/TakeDetailsOption.ts";
import { BrowserPool } from "./driver/BrowserPool.ts";
import type { ITestResult } from "./driver/ITestResult.ts";
import { OpenLimit } from "./driver/OpenLimit.ts";
import { PageServer } from "./driver/PageServer.ts";
import { ShapeOf } from "./driver/ShapeOf.ts";
import { TestRun } from "./driver/TestRun.ts";

/** The most starts of the app that the tests may need without their details, a few more than they do. */
const _startLimit = 145;

/** The same with the details, which some tests hold alone. */
const _detailedStartLimit = 160;

/** The number of slow tests that the run names. */
const _slowTests = 5;

/** The check that fails when the time is over, also when each test passed and only the end of a page is missing. */
const _lateEnd: ITestResult = {
    Name: "the tests and their pages end in time", Tries: [UnfinishedTry], Time: 0, Starts: 0,
};

/** Prints how long the tests took, with the slowest ones. */
function PrintTimes(engine: BrowserName, results: readonly ITestResult[], start: number): void {
    const slowest = [...results].sort((first, second) => second.Time - first.Time).slice(0, _slowTests)
        .map(result => `${result.Name} ${result.Time.toFixed(0)} ms`).join(", ");
    const seconds = ((performance.now() - start) / MillisecondsPerSecond).toFixed(1);
    console.log(`Slowest: ${slowest}\n${engine}: ${String(results.length)} tests in ${seconds} s`);
}

/** Runs the tests as the arguments say, and reports them. */
async function RunTests(): Promise<void> {
    const start = performance.now();
    const [hasDetails, [name, page, pictures, text = ""]] = TakeDetailsOption(process.argv.slice(2));
    const engine = BrowserNames.find(one => one === name);

    if (engine === undefined || page === undefined || pictures === undefined) {
        throw new Error("Usage: node RunTests.ts [--details] <chromium, firefox or webkit> <page> <pictures> [<text>]");
    }

    const server = new PageServer(page);
    const shape = ShapeOf(engine);
    const type = LoadPackage("playwright-core")[engine];
    const browsers = new BrowserPool(() => type.launch({ ...shape.Options, timeout: OpenLimit }), shape.Browsers);
    const run = new TestRun(engine, browsers, shape.Pages, await server.Start(), pictures);
    const hasEnded = await BeforeDeadline(run.Run(text, hasDetails).then(() => true)) ?? false;
    run.Stop();
    const results = hasEnded ? run.Results : [...run.Results, _lateEnd];
    PrintTimes(engine, results, start);
    await Within("the end of the browsers", browsers.End()).catch((error: unknown) => {
        console.log(String(error));
    });
    server.Stop();
    ReportPart({
        Part: `Interface ${hasDetails ? "with its details " : ""}in ${shape.Name}`, Checks: results,
        StartLimit: hasDetails ? _detailedStartLimit : _startLimit, RepeatedInputs: 0,
        Starts: results.reduce((sum, result) => sum + result.Starts, 0),
    });
}

await RunTests();

// A browser that does not end keeps the program alive.
process.exit();