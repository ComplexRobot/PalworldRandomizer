import type { DotNetAbsence } from "../Renderer/DotNetAbsence.js";
import type { IAppProgram } from "./IAppProgram.js";

/**
 * The app's program while it runs, "Waiting" while the app starts it or needs .NET for that, or "Stopped" once it ended
 * or did not start.
 */
export type ProgramState = IAppProgram | DotNetAbsence;