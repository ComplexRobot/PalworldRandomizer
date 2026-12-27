import type { IDotNetRelease } from "./IDotNetRelease.js";

/** What the page hands the worker that unpacks an archive of .NET. */
export interface IArchiveTask {
    /** The archive as it arrived. */
    readonly Archive: ArrayBuffer;

    /** The patch of .NET whose archive it should be. */
    readonly Release: IDotNetRelease;
}