import type { IAppProgram } from "./IAppProgram.js";
import type { IDotNetCandidate } from "./IDotNetCandidate.js";

/** Starts the app's program with the .NET. Throws an UnfitDotNetError when its launcher cannot use that .NET. */
export type ProgramStart = (dotNet: IDotNetCandidate) => Promise<IAppProgram>;