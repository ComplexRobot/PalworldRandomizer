import type { DotNetState } from "./DotNetState.js";

/** The installation of .NET by a host whose user may lack it. */
export interface IDotNetSetup {
    /** Hands the callback each state of the installation from now on, and the present one when it started before. */
    Watch(changed: (state: DotNetState) => void): void;

    /** Tries the installation again after it failed. */
    Retry(): void;
}