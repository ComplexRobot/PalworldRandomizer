import { parseTarGzip } from "nanotar";
import type { ArchiveAnswer } from "./ArchiveAnswer.js";
import { DotNetSetupError } from "./DotNetSetupError.ts";
import { HashOf } from "./HashOf.ts";
import type { IArchiveTask } from "./IArchiveTask.js";
import type { IDotNetFile } from "./IDotNetFile.js";

/** Checks the hash of the archive, unpacks it and tells its files, or why that failed. */
export async function UnpackArchive(task: IArchiveTask): Promise<ArchiveAnswer> {
    const { Archive: archive, Release: release } = task;
    const hash = await HashOf(new Uint8Array(archive));

    if (hash !== release.Hash.toLowerCase()) {
        const details = `${release.Address} has the hash ${hash}, not ${release.Hash}`;
        return { Kind: "Refused", Reason: "WrongHash", Details: details };
    }

    try {
        const entries = await parseTarGzip(archive);
        const files = entries.filter(entry => entry.type === "file")
            .map(entry => ({ Path: entry.name.replace(/^\.\//, ""), Data: entry.data ?? new Uint8Array() }));
        return { Kind: "Unpacked", Files: files };
    } catch (error: unknown) {
        return { Kind: "Refused", Reason: "BadAnswer", Details: String(error) };
    }
}

/** The files in the answer. Throws a DotNetSetupError when it holds none. */
export function FilesIn(answer: ArchiveAnswer): readonly IDotNetFile[] {
    if (answer.Kind === "Refused") {
        throw new DotNetSetupError(answer.Reason, answer.Details);
    }

    return answer.Files;
}