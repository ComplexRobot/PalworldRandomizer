import Path from "node:path";
import { ProgramEnding, WorkFolder } from "./Paths.ts";

/** The desktop app whose page asks the questions. */
export const AskingApp = Path.join(WorkFolder, `AskingApp${ProgramEnding}`);