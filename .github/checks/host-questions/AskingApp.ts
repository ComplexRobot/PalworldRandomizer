import Path from "node:path";
import { ProgramEnding, QuestionFolderPath } from "./Paths.ts";

/** The desktop app whose page asks the questions. */
export const AskingApp = Path.join(QuestionFolderPath, `AskingApp${ProgramEnding}`);