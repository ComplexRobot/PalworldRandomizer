import type { IDotNetFile } from "./IDotNetFile.js";
import type { IArchiveTask } from "./IArchiveTask.js";

/**
 * Gives the files in the archive of the task, which the caller cannot use afterwards. Throws a DotNetSetupError when
 * the hash of the archive is not the one of its release, or when the archive cannot be unpacked.
 */
export type UnpackDotNet = (task: IArchiveTask) => Promise<readonly IDotNetFile[]>;