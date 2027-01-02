import type { BrowserName } from "../../host-questions/BrowserName.ts";

/** What the runner knows of a test before it runs. */
export interface IListedTest {
    /** What the user would miss without the behavior. */
    readonly Name: string;

    /** Whether the test needs a page with a touch screen. */
    readonly HasTouch: boolean;

    /** Whether the test looks at small details alone, so that only a run with the details needs it. */
    readonly HasOnlyDetails: boolean;

    /** Whether the test brings errors about, which the page also prints on its console. */
    readonly HasErrors: boolean;

    /** The engines that can run it. */
    readonly Engines: readonly BrowserName[];
}