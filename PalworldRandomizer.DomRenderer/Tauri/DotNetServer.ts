import { parseTarGzip } from "nanotar";
import { DotNetSetupError } from "./DotNetSetupError.ts";
import { DotNetVersion } from "./DotNetVersion.ts";
import type { FetchFile } from "./FetchFile.js";
import { HashOf } from "./HashOf.ts";
import type { IDotNetFile } from "./IDotNetFile.js";
import type { IDotNetRelease } from "./IDotNetRelease.js";
import type { IDotNetServer } from "./IDotNetServer.js";
import { LoadFile } from "./LoadFile.ts";
import { NewestRuntime } from "./NewestRuntime.ts";

/** The address of Microsoft's list of the releases of the version. */
const _releases = `https://builds.dotnet.microsoft.com/dotnet/release-metadata/${DotNetVersion}/releases.json`;

/** The files in the archive. Throws a DotNetSetupError when it cannot be unpacked. */
async function FilesIn(archive: ArrayBuffer): Promise<readonly IDotNetFile[]> {
    try {
        const entries = await parseTarGzip(archive);
        return entries.filter(entry => entry.type === "file")
            .map(entry => ({ Path: entry.name.replace(/^\.\//, ""), Data: entry.data ?? new Uint8Array() }));
    } catch (error: unknown) {
        throw new DotNetSetupError("BadAnswer", error);
    }
}

/** Microsoft's server, for one system. Keeps everything that it loads in memory. */
export class DotNetServer implements IDotNetServer {
    /** Asks the server for a file. */
    private readonly _fetchFile: FetchFile;

    /** What .NET calls the system. */
    private readonly _runtimeId: string;

    /** Takes the function that asks the server, and what .NET calls the system. */
    public constructor(fetchFile: FetchFile, runtimeId: string) {
        this._fetchFile = fetchFile;
        this._runtimeId = runtimeId;
    }

    /** The newest patch of the version for which the app is built. */
    public async Newest(): Promise<IDotNetRelease> {
        const releases = await LoadFile(this._fetchFile, _releases, () => undefined);
        return NewestRuntime(new TextDecoder().decode(releases), this._runtimeId);
    }

    /**
     * Downloads the files of the patch, and unpacks them once their hash is the one that Microsoft publishes. Tells the
     * part of the archive that arrived, in percent, or null while that is unknown and during the other work.
     */
    public async Load(release: IDotNetRelease,
        progressed: (percent: number | null) => void): Promise<readonly IDotNetFile[]> {
        const archive = await LoadFile(this._fetchFile, release.Address, progressed);
        progressed(null);
        const hash = await HashOf(new Uint8Array(archive));

        if (hash !== release.Hash.toLowerCase()) {
            throw new DotNetSetupError("WrongHash", `${release.Address} has the hash ${hash}, not ${release.Hash}`);
        }

        return FilesIn(archive);
    }
}