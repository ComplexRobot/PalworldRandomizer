import { mkdirSync } from "node:fs";
import Path from "node:path";
import type { BrowserContext } from "playwright-core";
import { ErrorText } from "../../../../PalworldRandomizer.DomRenderer/Renderer/ErrorText.ts";
import { Within } from "../../host-questions/Within.ts";
import { BeforeDeadline } from "../../test-report/Deadline.ts";
import { Details } from "../../test-report/Details.ts";
import type { ICheckResult } from "../../test-report/ICheckResult.ts";
import { MostTries } from "../../test-report/MostTries.ts";
import { Shortened } from "../../test-report/Shortened.ts";
import { HoldTimers } from "../page/HoldTimers.ts";
import { NoteDotNet } from "../page/NoteDotNet.ts";
import { NoteLoads } from "../page/NoteLoads.ts";
import { NoteTexts } from "../page/NoteTexts.ts";
import { OfferReaders } from "../page/OfferReaders.ts";
import { OfferWrap } from "../page/OfferWrap.ts";
import type { PageChange } from "../page/PageChange.ts";
import { PageNames } from "../page/PageNames.ts";
import { AppToasts } from "./AppToasts.ts";
import { Attempt } from "./Attempt.ts";
import { Clock } from "./Clock.ts";
import { ErrorLog } from "./ErrorLog.ts";
import { GameFolder } from "./GameFolder.ts";
import type { IRunParts } from "./IRunParts.ts";
import type { ITestWorld } from "./ITestWorld.ts";
import type { IVersionTest } from "./IVersionTest.ts";
import { Publication } from "./Publication.ts";
import { Setup } from "./Setup.ts";
import { TestFailure } from "./TestFailure.ts";
import { Visit } from "./Visit.ts";

/** How many pages run side by side. Each start of .NET keeps two processors busy, so more pages gain nothing. */
const _workers = 2;

/** The milliseconds after which a test counts as failed. Its steps have a shorter limit of their own. */
const _testLimit = 60_000;

/** The milliseconds for what a failure tells of the page, which can stand still. */
const _describeLimit = 20_000;

/**
 * The milliseconds for the error log of a page that failed. They and those for its picture fit into the ones above, so
 * that the failure of a page that stands still names its last step.
 */
const _logLimit = 3_000;

/** The milliseconds for a new profile, which can need a new browser, and for the page in it. */
const _openLimit = 30_000;

/** The changes that every page gets. */
const _changes: readonly PageChange[] = [OfferWrap, OfferReaders, HoldTimers, NoteTexts, NoteDotNet, NoteLoads];

/** The number of quiet frames at the end of a test, in which an error can still come. */
const _endFrames = 6;

/** How many of the last requests and messages a failure shows. */
const _shownNotes = 8;

/** The text of the failure, with its place in the code unless the message says everything. */
function FailureText(error: unknown): string {
    return error instanceof TestFailure ? error.message : ErrorText(error);
}

/** The tests whose last try failed and that may run again, with their tries. */
function Failed(tries: ReadonlyMap<IVersionTest, Attempt[]>): readonly [IVersionTest, Attempt[]][] {
    return [...tries].filter(([, attempts]) => attempts.at(-1)?.Failure !== null && attempts.length < MostTries);
}

/** What one try of a test has of its own beside its profile. */
interface ITryParts extends Pick<ITestWorld, "Server" | "Files"> {
    /** Its number among the tries of the test. */
    readonly Number: number;
}

/** Runs the tests in one engine. */
export class TestRun {
    /** What the tests run with. */
    private readonly _parts: IRunParts;

    /** Takes what the tests run with. */
    public constructor(parts: IRunParts) {
        this._parts = parts;
    }

    /**
     * Runs the tests, and gives what became of each at the deadline at the latest. A test without an end by then counts
     * as failed, and so does one that did not run.
     */
    public async Run(tests: readonly IVersionTest[]): Promise<readonly ICheckResult[]> {
        const tries = new Map(tests.map((test): [IVersionTest, Attempt[]] => [test, []]));

        // The wait must not keep the program alive, because LateErrors.Settle waits until nothing does.
        if (await BeforeDeadline(this.RunAll(tries).then(() => true), false) === null) {
            console.error("The tests did not end before the deadline.");
        }

        this._parts.Late.End();
        return [...tries].map(([test, attempts]) => ({
            Name: test.Name, Tries: attempts.map(attempt => attempt.Failure),
        }));
    }

    /**
     * Runs every test once, side by side, and then the failed ones again, one at a time, until each passed or had
     * MostTries tries. An error that comes after the end of a try fails that try.
     */
    private async RunAll(tries: ReadonlyMap<IVersionTest, Attempt[]>): Promise<void> {
        const queue = [...tries];
        await Promise.all(Array.from({ length: _workers }, async () => {
            for (let next = queue.shift(); next !== undefined; next = queue.shift()) {
                await this.Try(...next);
            }
        }));
        await this.Settle();

        for (let failed = Failed(tries); failed.length > 0; failed = Failed(tries)) {
            for (const [test, attempts] of failed) {
                await this.Try(test, attempts);
            }

            await this.Settle();
        }
    }

    /** Ends the browser and waits for the errors that still come. */
    private async Settle(): Promise<void> {
        await this._parts.Browsers.Close();
        await this._parts.Late.Settle();
    }

    /** Runs the test once more and adds the try to the others. */
    private async Try(test: IVersionTest, attempts: Attempt[]): Promise<void> {
        const start = performance.now();
        const attempt = new Attempt(test.Name);
        attempts.push(attempt);
        console.log(`started: ${test.Name}`);
        const failure = await this._parts.Late.Watch(attempt,
            () => this.RunAndCleanUp(test, attempt, attempts.length));

        if (failure !== null) {
            attempt.Fail(failure);
        }

        attempt.End();
        const verdict = attempt.Failure === null ? "passed" : "FAILED";
        console.log(`${verdict} ${String(Math.round(performance.now() - start))} ms: ${test.Name}`);

        if (attempt.Failure !== null) {
            console.log(attempt.Failure);
        }
    }

    /**
     * Runs the test with a server, game files and a profile of its own, ends these three, and gives what went wrong
     * with any of it or null.
     */
    private async RunAndCleanUp(test: IVersionTest, attempt: Attempt, number: number): Promise<string | null> {
        const ends = new Map<string, () => unknown>();
        const failures = [await this.RunInProfile(test, attempt, number, ends).then(() => null, FailureText)];

        // The profile came last and ends first. A browser that died can leave its end without an answer.
        for (const [name, end] of [...ends].reverse()) {
            failures.push(await Within(name, Promise.resolve().then(end)).then(() => null, FailureText));
        }

        const texts = failures.filter(failure => failure !== null);
        return texts.length === 0 ? null : texts.join("\n");
    }

    /** Makes the server, the game files and the profile, adds the end of each one by its name, and runs the test. */
    private async RunInProfile(test: IVersionTest, attempt: Attempt, number: number,
        ends: Map<string, () => unknown>): Promise<void> {
        const server = await Publication.Start(this._parts.App, test.Faults ?? {});
        ends.set("the end of the server", () => {
            server.Stop();
        });
        const files = new GameFolder(this._parts.GameFiles, this._parts.Work);
        ends.set("the end of the game files", () => {
            files.Delete();
        });
        const context = await Within("a new profile", this._parts.Browsers.Open(test), _openLimit);
        ends.set("the end of the profile", async () => context.close());
        await this.RunOnPage(test, attempt, context, { Server: server, Files: files, Number: number });
    }

    /** Runs the test on a new page. Fails with the state of the page when the test does. */
    private async RunOnPage(test: IVersionTest, attempt: Attempt, context: BrowserContext,
        { Server: server, Files: files, Number: number }: ITryParts): Promise<void> {
        const visit = await Within("a new page", this.Open(test, context, server.Address), _openLimit);
        const world: ITestWorld = {
            Visit: visit, Clock: new Clock(visit), Setup: new Setup(visit), Toasts: new AppToasts(visit),
            Log: new ErrorLog(visit), Server: server, Files: files,
        };

        try {
            await Within("the test", this.Act(test, world), _testLimit);
        } catch (error: unknown) {
            const name = `${this._parts.Engine} ${test.Name} ${String(number)}`;
            const state = await Within("the state of the page", this.Describe(error, world, name), _describeLimit)
                .catch((silence: unknown) => [error, silence].map(FailureText).join("\n"));
            throw new TestFailure(state);
        } finally {
            visit.Details.Wrong.forEach(detail => {
                attempt.Fail(detail);
            });
        }
    }

    /** Opens a page in the profile that gets the changes of the test. */
    private async Open(test: IVersionTest, context: BrowserContext, address: string): Promise<Visit> {
        await context.addInitScript(names => {
            window.PageNames = names;
        }, PageNames);

        for (const change of [..._changes, ...test.Changes ?? []]) {
            await context.addInitScript(change);
        }

        return Visit.Open(context, address, this._parts.Engine === "chromium",
            new Details(this._parts.HasDetails));
    }

    /** Runs the steps, and then requires that nothing went wrong beside them until the page closes. */
    private async Act(test: IVersionTest, world: ITestWorld): Promise<void> {
        const { Visit: visit, Server: server, Log: log } = world;
        await test.Run(world);
        await visit.BecomesIdle(_endFrames);
        visit.Holds("requests outside of the app", [...server.OutsidePaths, ...visit.OutsideRequests], []);
        const entries = await log.Others(test.Errors);
        await visit.Page.close();
        const errors = visit.Errors.filter(error => test.Errors?.test(error) !== true);
        visit.Holds("uncaught errors and entries of the error log that the test did not cause",
            { Errors: errors, Entries: entries }, { Errors: [], Entries: [] });
    }

    /** The error with what the page and the server noted, and saves a picture of the page. */
    private async Describe(error: unknown, { Visit: visit, Log: log, Server: server }: ITestWorld,
        name: string): Promise<string> {
        mkdirSync(this._parts.Pictures, { recursive: true });
        const picture = Path.join(this._parts.Pictures, `${name.replaceAll(/\W+/g, "-")}.png`);
        const saved = await visit.Page.screenshot({ path: picture }).then(() => Path.basename(picture), String);
        const logged = await Within("the error log", log.Text(), _logLimit).catch(String);
        return [
            FailureText(error),
            `last step: ${visit.LastStep}`,
            `picture: ${saved}`,
            `error log: ${logged}`,
            `uncaught errors: ${visit.Errors.slice(-_shownNotes).join("\n")}`,
            `console: ${visit.Console.slice(-_shownNotes).join("\n")}`,
            `last requests: ${server.Paths.slice(-_shownNotes).join(" ")}`,
        ].map(Shortened).join("\n");
    }
}