import type { LaunchOptions } from "playwright-core";

/** How the tests spread over an engine. */
export interface IEngineShape {
    /** The name of the engine in the report. */
    readonly Name: string;

    /** The number of browsers. */
    readonly Browsers: number;

    /** The number of pages that run tests at the same time, which spread over the browsers. */
    readonly Pages: number;

    /** How the browsers start. */
    readonly Options: LaunchOptions;
}