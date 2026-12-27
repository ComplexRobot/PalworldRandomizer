import type { IGameFiles } from "../Host/IGameFiles.js";
import type { TestGameData } from "../Host/TestHost.ts";
import { GameFileNames } from "./GameFileNames.ts";

/** The requests for a test of the files that a test planned. */
type Requests = ReturnType<typeof TestGameData>["Requests"];

/** What a host does that kept both files, each with its name as its text. */
export function WithBothKept(): Pick<IGameFiles, "ReadKept"> {
    return { ReadKept: name => Promise.resolve({ Text: name }) };
}

/** The texts of both files in each of the requests. */
export function RequestedPaths(requests: Requests): readonly (readonly string[])[] {
    return requests.map(({ Files: files }) => GameFileNames.map(name => files[name].Text));
}