import type { IAppProgram } from "./IAppProgram.js";

/**
 * Starts the app's program with the .NET in the folder, or with one that its launcher finds for null. Throws a
 * MissingDotNetError when that .NET does not fit.
 */
export type ProgramStart = (dotNetFolder: string | null) => Promise<IAppProgram>;