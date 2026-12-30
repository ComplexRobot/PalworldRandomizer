import type { IFileResult } from "./IFileResult.ts";
import { TestProcess } from "./TestProcess.ts";

/**
 * Has the process, which loads the bundle, run files from the queue until it is empty. The file after one that failed
 * beside its tests gets a new process, because that one can have left something behind. The last file of a process
 * fails when the process ends badly, and each file for the errors that its work brought later. Returns what became of
 * each file.
 */
export async function EmptyQueue(queue: string[], first: TestProcess,
    bundle: string): Promise<readonly IFileResult[]> {
    const results: IFileResult[] = [];
    const lateErrors = new Map<string, string>();
    let process = first;
    process.Load(bundle);

    for (let file = queue.shift(); file !== undefined;) {
        const run = await process.Run(file);
        const next = queue.shift();
        const end = next === undefined || run.Failure !== null ? await process.End() : null;
        results.push({ File: file, ...run, Failure: run.Failure ?? end?.Failure ?? null });
        end?.LateErrors.forEach((failure, late) => lateErrors.set(late, failure));

        if (end !== null && next !== undefined) {
            process = new TestProcess();
            process.Load(bundle);
        }

        file = next;
    }

    const { Failure: failure } = await process.End();

    if (failure !== null && results.length === 0) {
        throw new Error(`A process of the tests got no file. ${failure}`);
    }

    return results.map(result => ({ ...result, Failure: result.Failure ?? lateErrors.get(result.File) ?? null }));
}