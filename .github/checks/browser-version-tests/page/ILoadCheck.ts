import type { IDotNetCalls } from "./IDotNetCalls.ts";

/** What a test of the calls of .NET keeps in the page. */
export interface ILoadCheck {
    /** The calls. */
    readonly Calls: IDotNetCalls;

    /** The states that .NET told since the last look. */
    States: Record<string, unknown>[];

    /** The end of each request. */
    readonly Loads: Promise<void>[];

    /** The object with the files of each request, while something holds it. */
    readonly Handed: WeakRef<object>[];

    /** How often .NET asked for bytes of a held file. */
    HeldReads: number;

    /** The longest time in milliseconds for which the page stood still since WatchPauses. */
    LongestPause: number;

    /** Gives the bytes of the held files. */
    readonly Release: () => void;

    /**
     * Has .NET load the picked files, and gives the number of the request. A held archive gives no byte before
     * Release.
     */
    readonly Load: (archive: string, mappings: string, isHeld: boolean) => number;
}