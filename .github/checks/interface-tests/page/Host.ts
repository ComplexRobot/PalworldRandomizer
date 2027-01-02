import { BrowserNames } from "../../host-questions/BrowserName.ts";
import type { IPageTests } from "../driver/IPageTests.ts";
import type { ITestEnd } from "../driver/ITestEnd.ts";
import { Tests } from "../tests/Tests.ts";
import { Clock } from "./Clock.ts";
import type { ITest } from "./ITest.ts";
import { ListenerNotes } from "./ListenerNotes.ts";
import { TestApp } from "./TestApp.ts";
import { Rest } from "./Waiting.ts";

/** The errors of a test that ended. */
interface IEndedTest {
    /** The name of the test. */
    readonly Name: string;

    /** The error logs of its starts of the app, which still grow when an error comes late. */
    readonly Logs: readonly (readonly string[])[];

    /** How many errors they held at its end. */
    readonly Count: number;
}

/** The tests that ended on this page, and what runs them. */
class PageRun {
    /** The app of the page. */
    private readonly _app: TestApp;

    /** The tests that ended. */
    private readonly _ended: IEndedTest[] = [];

    /** Creates the run of the app. */
    constructor(app: TestApp) {
        this._app = app;
    }

    /** Runs the test in a start of the app of its own, with its details if asked. */
    async Run(test: ITest, hasDetails: boolean): Promise<ITestEnd> {
        const before = this._app.Starts;
        const logs = this._app.Begin(hasDetails);
        const wanted = test.Errors ?? 0;
        let failure: string | null = null;

        try {
            await this._app.Start(test.World ?? {});
            await test.Run(this._app);
            await this._app.Check();
        } catch (error) {
            failure = error instanceof Error ? error.message : String(error);
        }

        const errors = logs.flat();
        this._ended.push({ Name: test.Name, Logs: logs, Count: errors.length });
        const steps = [
            ...failure === null ? [] : [failure],
            ...errors.length === wanted ? []
                : [`wanted ${String(wanted)} errors in the log, saw ${String(errors.length)}`],
        ];
        const lines = [
            ...steps.length === 0 ? []
                : [this._app.Place, ...steps, ...errors.map(error => `error log: ${error.slice(0, 500)}`)],
            ...this._app.WrongDetails,
        ];
        return {
            Failure: lines.length === 0 ? null : lines.join("\n"), HasError: errors.length > wanted,
            Starts: this._app.Starts - before,
        };
    }

    /** The errors that came after the end of each test, once all that is still on its way arrived. */
    async LateErrors(): Promise<Readonly<Record<string, string>>> {
        await Rest();
        return Object.fromEntries(this._ended.splice(0)
            .map(({ Name: name, Logs: logs, Count: count }) => [name, logs.flat().slice(count)] as const)
            .filter(([, errors]) => errors.length > 0)
            .map(([name, errors]) => [name, errors.join("\n").slice(0, 2000)]));
    }
}

/** Offers the tests to the runner. */
function OfferTests(): void {
    const names = Tests.map(test => test.Name);
    const twice = names.find((name, index) => names.indexOf(name) !== index);

    if (twice !== undefined) {
        throw new Error(`Two tests have the name "${twice}".`);
    }

    const clock = new Clock();
    const listeners = new ListenerNotes();
    const app = new TestApp(clock, listeners);
    const run = new PageRun(app);
    clock.Install();

    // Only now, since the start of a test removes each listener that came after this, and the tests need their own.
    [window, document, matchMedia("(pointer: coarse)")].forEach(target => {
        listeners.Watch(target);
    });
    const offered: IPageTests = {
        List: Tests.map(test => ({
            Name: test.Name, HasTouch: test.HasTouch === true, HasErrors: test.Errors !== undefined,
            HasOnlyDetails: test.HasOnlyDetails === true, Engines: test.Engines ?? BrowserNames,
        })),

        /** Runs the test of the name. */
        async Run(name, hasDetails) {
            const test = Tests.find(one => one.Name === name);

            if (test === undefined) {
                throw new Error(`No test has the name "${name}".`);
            }

            return run.Run(test, hasDetails);
        },

        /** Gives those of the run of the page. */
        LateErrors() {
            return run.LateErrors();
        },
    };
    Object.assign(window, { PageTests: offered });
}

OfferTests();