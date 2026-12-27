import type { ArchiveAnswer } from "./ArchiveAnswer.js";
import { DotNetSetupError } from "./DotNetSetupError.ts";
import type { IArchiveTask } from "./IArchiveTask.js";
import type { IDotNetFile } from "./IDotNetFile.js";
import { FilesIn } from "./UnpackArchive.ts";

/** The script of the worker, beside the page. */
const _script = "ArchiveWorker.js";

/** Hands the worker the task and waits for its answer. Fails with a DotNetSetupError when the worker does. */
function Ask(worker: Worker, task: IArchiveTask): Promise<ArchiveAnswer> {
    return new Promise((resolve, reject) => {
        worker.addEventListener("message", (event: MessageEvent<ArchiveAnswer>) => {
            resolve(event.data);
        });
        worker.addEventListener("error", event => {
            reject(new DotNetSetupError("BadAnswer", `${_script} failed: ${event.message}`));
        });
        worker.postMessage(task, [task.Archive]);
    });
}

/**
 * Gives the files in the archive of the task, which the caller cannot use afterwards. A worker unpacks them, because
 * the page would answer neither keys nor clicks meanwhile. Throws a DotNetSetupError when that fails.
 */
export async function UnpackInWorker(task: IArchiveTask): Promise<readonly IDotNetFile[]> {
    const worker = new Worker(_script, { type: "module" });

    try {
        return FilesIn(await Ask(worker, task));
    } finally {
        worker.terminate();
    }
}