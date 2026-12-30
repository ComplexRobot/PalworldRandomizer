import { writeFileSync } from "node:fs";
import { availableParallelism } from "node:os";
import { BundleTests } from "./BundleTests.ts";
import { EmptyQueue } from "./EmptyQueue.ts";
import type { IFileResult } from "./IFileResult.ts";
import { WithSourcePlaces } from "./SourcePlaces.ts";
import { TestProcess } from "./TestProcess.ts";

/** The number of processes that run all tests. One processor stays for this process and the memory cleaner. */
const _processCount = Math.max(1, availableParallelism() - 1);

/** The result with the places of its failures in the source files. */
function WithPlaces({ File: file, Failure: failure, Results: results }: IFileResult, bundle: string): IFileResult {
    /** The failure with the places. */
    const withPlaces: (text: string | null) => string | null =
        text => text === null ? null : WithSourcePlaces(text, bundle);
    return {
        File: file, Failure: withPlaces(failure),
        Results: results.map(({ Name: name, Failure: text }) => ({ Name: name, Failure: withPlaces(text) })),
    };
}

/** Runs the tests of all files, or of the one that is named, and writes what became of them into the result file. */
async function RunTests(): Promise<void> {
    const [, , resultFile, testFile] = process.argv;

    if (resultFile === undefined) {
        throw new Error("Usage: node TestRunner/RunTests.ts <file for the results> [<test file>]");
    }

    // The processes load what they can while this one bundles the tests.
    const processes = Array.from({ length: testFile === undefined ? _processCount : 1 }, () => new TestProcess());
    const { Files: files, Path: bundle } = await BundleTests(testFile);
    const queue = [...files];
    const results = (await Promise.all(processes.map(process => EmptyQueue(queue, process, bundle)))).flat();
    const count = results.reduce((sum, { Results: tests }) => sum + tests.length, 0);
    console.log(`${String(count)} tests in ${String(files.length)} files.`);
    writeFileSync(resultFile, JSON.stringify(results.map(result => WithPlaces(result, bundle))));
}

await RunTests();