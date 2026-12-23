import type { IDotNetFile } from "./IDotNetFile.js";

/**
 * Downloads the files of .NET and tells the part that arrived, in percent, or null while that is unknown. Throws a
 * DotNetSetupError when the download fails.
 */
export type DotNetDownload = (progressed: (percent: number | null) => void) => Promise<readonly IDotNetFile[]>;