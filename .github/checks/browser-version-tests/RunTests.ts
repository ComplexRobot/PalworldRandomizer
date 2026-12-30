// Usage: node .github/checks/browser-version-tests/RunTests.ts [--details] <engine> [<job>/<jobs>]
// Runs the tests of the browser version in the engine, which is chromium, firefox or webkit. They need the app in
// .publish/Browser/wwwroot, npm ci in the folder of the renderer and .github/checks/install_browser.sh. Leaves out what
// the tests see of small details, such as a place or a speed, unless the option --details asks for them. With 1/2, it
// runs every second test of the engine, from the first one on, and with 2/2 the others, so that two jobs share them.
// Writes the made-up game files with Python first.
import { execFileSync } from "node:child_process";
import Path from "node:path";
import { MillisecondsPerSecond } from "../../../PalworldRandomizer.DomRenderer/Renderer/MillisecondsPerSecond.ts";
import { type BrowserName, BrowserNames } from "../host-questions/BrowserName.ts";
import { BrowserPageFolder, GameFileScript } from "../host-questions/Paths.ts";
import { ReportPart } from "../test-report/ReportPart.ts";
import { TakeDetailsOption } from "../test-report/TakeDetailsOption.ts";
import { Browsers } from "./driver/Browsers.ts";
import { LargeAreas, LargeCharacters } from "./driver/LargeGame.ts";
import { LateErrors } from "./driver/LateErrors.ts";
import { PublishedFiles } from "./driver/PublishedFiles.ts";
import { TestRun } from "./driver/TestRun.ts";
import { VersionTests } from "./tests/VersionTests.ts";

/** The most pages that the tests of each engine may need in all jobs together, one for each test. */
const _startLimits: ReadonlyMap<BrowserName, number> = new Map([["chromium", 26], ["firefox", 5], ["webkit", 5]]);

/**
 * The script that writes the large archive. It gets the folder of GameFileScript, the path of the archive and the
 * numbers of its areas and characters.
 */
const _writeLarge = "import sys; sys.path.insert(0, sys.argv[1]); import made_up_game_files as files; "
    + "open(sys.argv[2], 'wb').write(files.large_archive(int(sys.argv[3]), int(sys.argv[4])))";

/** The engine of the name. */
function EngineOf(name: string | undefined): BrowserName {
    const engine = BrowserNames.find(one => one === name);

    if (engine === undefined) {
        throw new Error(`No tests run in the engine ${String(name)}.`);
    }

    return engine;
}

/** The number of the job and that of all jobs, from a text such as 1/2. */
function ShareOf(text: string): readonly [number, number] {
    const [job = NaN, jobs = NaN] = text.split("/").map(Number);

    if (!Number.isInteger(job) || !Number.isInteger(jobs) || job < 1 || job > jobs) {
        throw new Error(`${text} is no share of the tests, such as 1/2.`);
    }

    return [job, jobs];
}

/** Writes the made-up game files into the folder. */
function WriteGameFiles(folder: string): void {
    execFileSync("python3", ["-B", GameFileScript, folder]);
    execFileSync("python3", ["-B", "-c", _writeLarge, Path.dirname(GameFileScript),
        Path.join(folder, "archive_large.pak"), String(LargeAreas), String(LargeCharacters)]);
}

/** Runs the share of the tests that the arguments name, and reports them. */
async function Main(values: readonly string[]): Promise<void> {
    const [hasDetails, [engineName, share = "1/1"]] = TakeDetailsOption(values);
    const engine = EngineOf(engineName);
    const [job, jobs] = ShareOf(share);
    const temporary = process.env.RUNNER_TEMP ?? ".build";
    const work = Path.resolve(temporary, "browser-version");
    const files = Path.join(work, "made-up");
    WriteGameFiles(files);
    const tests = VersionTests.filter(test => test.Engines.includes(engine))
        .filter((...[, place]) => place % jobs === job - 1);
    const start = performance.now();
    const run = new TestRun({
        Engine: engine, App: new PublishedFiles(BrowserPageFolder), Browsers: new Browsers(engine, work),
        Late: new LateErrors(), GameFiles: files, Work: work, HasDetails: hasDetails,
        Pictures: Path.resolve(temporary, "browser-version-pictures"),
    });
    const checks = await run.Run(tests);
    console.log(`Tests in ${engine}: ${((performance.now() - start) / MillisecondsPerSecond).toFixed(1)} s`);
    ReportPart({
        Part: `Browser version ${hasDetails ? "with its details " : ""}in ${engine}, job ${share}`, Checks: checks,
        Starts: tests.length,
        StartLimit: Math.ceil((_startLimits.get(engine) ?? 0) / jobs), RepeatedInputs: 0,
    });
}

try {
    await Main(process.argv.slice(2));
    // What a test left open must not keep the program from its end.
    process.exit(0);
} catch (error: unknown) {
    console.error(error);
    process.exit(1);
}