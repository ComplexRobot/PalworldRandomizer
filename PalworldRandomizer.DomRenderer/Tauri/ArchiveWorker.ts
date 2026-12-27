import type { IArchiveTask } from "./IArchiveTask.js";
import { UnpackArchive } from "./UnpackArchive.ts";

/** Unpacks the archive and hands the page its files, whose data moves there without a copy. */
async function Answer(task: IArchiveTask): Promise<void> {
    const answer = await UnpackArchive(task);
    const files = answer.Kind === "Unpacked" ? answer.Files : [];
    const buffers = new Set(files.map(file => file.Data.buffer).filter(buffer => buffer instanceof ArrayBuffer));
    postMessage(answer, { transfer: [...buffers] });
}

addEventListener("message", (event: MessageEvent<IArchiveTask>) => {
    Answer(event.data).catch(reportError);
});