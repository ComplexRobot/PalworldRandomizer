import { IsFileResult } from "../../../PalworldRandomizer.DomRenderer/TestRunner/ResultForms.ts";
import type { IFileFailures } from "./IFileFailures.ts";
import { MergeResults } from "./MergeResults.ts";

/** Reads what the runner of the renderer wrote. A test gets the name of its file, the separator and its own name. */
export function ReadFileResults(json: string, separator: string): IFileFailures {
    const results: unknown = JSON.parse(json);

    if (!Array.isArray(results) || !results.every(IsFileResult)) {
        throw new Error("The runner of the TypeScript tests wrote no list of test files.");
    }

    const tests = results.flatMap(({ File: file, Results: each }) =>
        each.map(({ Name: name, Failure: failure }) => [`${file}${separator}${name}`, failure] as const));
    return {
        Tests: MergeResults(tests),
        Files: new Map(results.map(({ File: file, Failure: failure }) => [file, failure])),
    };
}