import { BrowserNames } from "../../host-questions/BrowserName.ts";
import { Archive } from "../driver/GameFolder.ts";
import type { IVersionTest } from "../driver/IVersionTest.ts";
import type { Visit } from "../driver/Visit.ts";
import { HoldIcons } from "../page/HoldIcons.ts";
import { Chromium } from "./Engines.ts";
import { ReleaseIcons, WaitsForIcons } from "./HeldIcons.ts";
import { Status, Toasts } from "./Texts.ts";

/** The name of the error that .NET throws at the call that ends it. */
const _endError = "ExitStatus";

/** A way in which .NET ends. */
interface IDotNetEnd {
    /** The cause, for the name of the test. */
    readonly Cause: string;

    /** The engines in which the test runs. */
    readonly Engines: IVersionTest["Engines"];

    /** What the error log then holds, and which uncaught errors may come. Without memory, .NET can also fall silent. */
    readonly Errors: RegExp;

    /** Whether the end comes from the memory that the test takes. */
    readonly TakesMemory: boolean;

    /** Ends .NET. Runs in the page. */
    readonly End: () => Promise<void>;
}

/** Each way in which .NET ends during a loading. */
const _ends: readonly IDotNetEnd[] = [{
    Cause: "runs out of memory",
    Engines: BrowserNames,
    Errors: /\.NET (?:ended|does not answer any more|runtime already exited)/,
    TakesMemory: true,

    /** Takes the memory of .NET. */
    async End() {
        const calls = await window.StartedDotNet;

        // Takes the blocks from large to small. While more is left, chance decides which request of .NET fails first.
        const [largestBlock, smallestBlock] = [2 ** 28, 16];

        for (let size = largestBlock; size >= smallestBlock; size /= 2) {
            while (calls?.TakeMemory(size) === true) {
                // The next block follows.
            }
        }
    },
}, {
    Cause: "exits",
    Engines: Chromium,
    Errors: /\.NET ended with the exit code 1/,
    TakesMemory: false,

    /** Exits. */
    async End() {
        (await window.StartedDotNet)?.Exit(1);
    },
}, {
    Cause: "meets a fault",
    Engines: Chromium,
    Errors: /\.NET ended by a fault/,
    TakesMemory: false,

    /** Has .NET meet a fault. */
    async End() {
        (await window.StartedDotNet)?.Abort();
    },
}];

/** Ends .NET, and lets it have the database, for which it waited. */
async function EndDotNet(visit: Visit, { End: end, TakesMemory: takesMemory }: IDotNetEnd): Promise<void> {
    await visit.Page.evaluate(end).catch((error: unknown) => {
        if (!(error instanceof Error) || !error.message.includes(_endError)) {
            throw error;
        }
    });
    await visit.Shows("whether the test took memory of .NET", () => window.TakenBlocks > 0, takesMemory);
    await ReleaseIcons(visit);
}

/**
 * The tests of a .NET that ends while it loads the game. A test of the logic has no .NET whose threads and memory can
 * end during a call, each in the way of its engine.
 */
export const DotNetEndTests: readonly IVersionTest[] = _ends.map(end => ({
    Name: `The app tells once that its work on the files has stopped when .NET ${end.Cause}`,
    Engines: end.Engines,
    Changes: [HoldIcons],
    Errors: end.Errors,

    /** Ends .NET during a loading. */
    async Run({ Visit: visit, Clock: clock, Setup: setup, Toasts: toasts, Log: log, Files: files }) {
        await visit.Start();
        await setup.GiveBoth(files);
        await WaitsForIcons(visit);
        await setup.Says("Setup during the loading", Status.Loading);
        await toasts.Forget();
        await EndDotNet(visit, end);
        await clock.PassUnanswered();
        await setup.Says(`Setup after .NET ${end.Cause}`, Status.Stopped);
        files.Put("archive_later_version.pak", Archive);
        await setup.Give(files, Archive);
        await setup.Says("Setup after the choice of another file", Status.Stopped);
        await toasts.Came("the toasts about the end", [Toasts.Ended]);
        await log.HasAtLeast("the end of .NET", end.Errors, 1);
    },
}));