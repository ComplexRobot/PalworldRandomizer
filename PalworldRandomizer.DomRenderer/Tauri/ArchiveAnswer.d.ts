import type { DotNetFailure } from "../UI/Host/DotNetFailure.js";
import type { IDotNetFile } from "./IDotNetFile.js";

/** What the worker that unpacks an archive of .NET answers. It holds no error, which would lose its type on the way. */
export type ArchiveAnswer = {
    /** The archive is the right one and could be unpacked. */
    readonly Kind: "Unpacked";

    /** The files in it. */
    readonly Files: readonly IDotNetFile[];
} | {
    /** The archive is not the right one or could not be unpacked. */
    readonly Kind: "Refused";

    /** Why the installation fails with it. */
    readonly Reason: DotNetFailure;

    /** The details for a developer. */
    readonly Details: string;
};