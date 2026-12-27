import type { DotNetAbsence } from "./DotNetAbsence.js";
import type { IGameDataCalls } from "./IGameDataCalls.js";

/** The calls into .NET while it runs, or why it takes none. */
export type DotNetAccess<OpenFile> = IGameDataCalls<OpenFile> | DotNetAbsence;