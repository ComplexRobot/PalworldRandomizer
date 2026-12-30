import type { BrowserName } from "../../host-questions/BrowserName.ts";
import type { PageChange } from "../page/PageChange.ts";
import type { IServerFaults } from "./IServerFaults.ts";
import type { ITestWorld } from "./ITestWorld.ts";

/** A test of the browser version, which gets a new profile of the browser and a server of its own. */
export interface IVersionTest {
    /** What the user would miss. */
    readonly Name: string;

    /** The engines in which the test runs. */
    readonly Engines: readonly BrowserName[];

    /** What the server does wrong. */
    readonly Faults?: IServerFaults;

    /** The changes that each page of the test gets before the app runs. */
    readonly Changes?: readonly PageChange[];

    /** Whether the browser blocks the storage of every site. */
    readonly BlocksStorage?: boolean;

    /** Whether Chromium keeps the pages that the user left and can show them again, which Playwright switches off. */
    readonly KeepsLeftPages?: boolean;

    /** Whether the page looks like the browser of an iPad. */
    readonly IsIPad?: boolean;

    /**
     * What the test makes fail: the pattern of the uncaught errors and of the entries in the error log that may come
     * beside those for which the test asks.
     */
    readonly Errors?: RegExp;

    /** Runs the steps. */
    Run(world: ITestWorld): Promise<void>;
}