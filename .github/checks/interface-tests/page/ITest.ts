import type { BrowserName } from "../../host-questions/BrowserName.ts";
import type { IWorld } from "./IWorld.ts";
import type { TestApp } from "./TestApp.ts";

/** A test of the interface with a start of the app of its own. */
export interface ITest {
    /** What the user would miss without the behavior. */
    readonly Name: string;

    /** What differs from the usual world. */
    readonly World?: Partial<IWorld>;

    /** Whether the page belongs to a device with a touch screen and no mouse. */
    readonly HasTouch?: boolean;

    /** The engines whose driver has the input of the test. All of them unless it is given. */
    readonly Engines?: readonly BrowserName[];

    /**
     * Whether the test looks at small details alone, and its steps only lead to them. A run without the details then
     * leaves it out.
     */
    readonly HasOnlyDetails?: boolean;

    /** The errors that the test brings about in the log. None unless it is given. */
    readonly Errors?: number;

    /** Uses the app and looks at what it shows. */
    Run(app: TestApp): Promise<void>;
}

/** The engines with contrast themes. Safari has none, so WebKit only answers the media query for one. */
export const WithContrast: readonly BrowserName[] = ["chromium", "firefox"];