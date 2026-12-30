import type { IDotNetRuntime } from "./IDotNetRuntime.js";

/** The list of the page in which each runtime of .NET notes itself. */
export declare interface IRuntimeList {
    /** Finds the runtime of the number. */
    (id: number): IDotNetRuntime | undefined;

    /** The part of the list that the scripts of .NET call. */
    __list: {
        /** Finds the runtime of the number. */
        readonly getRuntime: (id: number) => IDotNetRuntime | undefined;

        /** Takes the runtime into the list and gives its number. */
        readonly registerRuntime: (runtime: IDotNetRuntime) => number;
    };
}