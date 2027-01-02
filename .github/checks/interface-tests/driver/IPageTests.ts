import type { IListedTest } from "./IListedTest.ts";
import type { ITestEnd } from "./ITestEnd.ts";

/** What the script in the page offers to the runner. */
export interface IPageTests {
    /** The tests. */
    readonly List: readonly IListedTest[];

    /** Runs the test of the name, with its details if asked. */
    Run(name: string, hasDetails: boolean): Promise<ITestEnd>;

    /**
     * The errors that the app of a test logged after the end of the test, by the names of the tests. Call it once,
     * after the last test.
     */
    LateErrors(): Promise<Readonly<Record<string, string>>>;
}