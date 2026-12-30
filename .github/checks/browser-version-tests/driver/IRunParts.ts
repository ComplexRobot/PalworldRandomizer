import type { BrowserName } from "../../host-questions/BrowserName.ts";
import type { Browsers } from "./Browsers.ts";
import type { LateErrors } from "./LateErrors.ts";
import type { PublishedFiles } from "./PublishedFiles.ts";

/** What the tests of one engine run with. */
export interface IRunParts {
    /** The engine. */
    readonly Engine: BrowserName;

    /** The published app. */
    readonly App: PublishedFiles;

    /** The browser. */
    readonly Browsers: Browsers;

    /** What takes the errors that come outside of the steps. */
    readonly Late: LateErrors;

    /** The folder with the made-up game files. */
    readonly GameFiles: string;

    /** The folder for what the tests write. */
    readonly Work: string;

    /** The folder for the pictures of failed tests. */
    readonly Pictures: string;

    /** Whether the tests look at their small details too. */
    readonly HasDetails: boolean;
}