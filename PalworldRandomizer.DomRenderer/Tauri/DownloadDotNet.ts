import { parseTarGzip } from "nanotar";
import { DotNetSetupError } from "./DotNetSetupError.ts";
import { DotNetVersion } from "./DotNetVersion.ts";
import type { FetchFile } from "./FetchFile.js";
import type { IDotNetFile } from "./IDotNetFile.js";
import { LoadFile } from "./LoadFile.ts";
import { NewestRuntime } from "./NewestRuntime.ts";

/** The address of Microsoft's list of the releases of the version. */
const _releases = `https://builds.dotnet.microsoft.com/dotnet/release-metadata/${DotNetVersion}/releases.json`;

/** The base of hexadecimal digits. */
const _hexadecimal = 16;

/** The SHA-512 hash of the data, in lowercase hexadecimal digits. */
async function HashOf(data: ArrayBuffer): Promise<string> {
    const hash = await crypto.subtle.digest("SHA-512", data);
    return Array.from(new Uint8Array(hash), byte => byte.toString(_hexadecimal).padStart(2, "0")).join("");
}

/** The files in the archive. */
async function FilesIn(archive: ArrayBuffer): Promise<readonly IDotNetFile[]> {
    const entries = await parseTarGzip(archive);
    return entries.filter(entry => entry.type === "file")
        .map(entry => ({ Path: entry.name.replace(/^\.\//, ""), Data: entry.data ?? new Uint8Array() }));
}

/**
 * Loads the newest patch of .NET for the system from Microsoft and unpacks it once its hash is the one that Microsoft
 * publishes. Keeps everything in memory. Tells the part of the archive that arrived, in percent, or null while that is
 * unknown and during the other work. Throws a DotNetSetupError when the download fails.
 */
export async function DownloadDotNet(fetchFile: FetchFile, runtimeId: string,
    progressed: (percent: number | null) => void): Promise<readonly IDotNetFile[]> {
    const releases = await LoadFile(fetchFile, _releases, () => {
        progressed(null);
    });
    const download = NewestRuntime(new TextDecoder().decode(releases), runtimeId);
    const archive = await LoadFile(fetchFile, download.Address, progressed);
    progressed(null);
    const hash = await HashOf(archive);

    if (hash !== download.Hash.toLowerCase()) {
        throw new DotNetSetupError("WrongHash", `${download.Address} has the hash ${hash}, not ${download.Hash}`);
    }

    return FilesIn(archive);
}