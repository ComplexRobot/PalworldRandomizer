import type { IDotNetFile } from "./IDotNetFile.js";
import type { IDotNetRelease } from "./IDotNetRelease.js";

/** What Microsoft offers for the system of the app. Each function throws a DotNetSetupError when it fails. */
export interface IDotNetServer {
    /** The newest patch of the version for which the app is built. */
    Newest(): Promise<IDotNetRelease>;

    /**
     * Downloads the files of the patch and tells the part that arrived, in percent, or null while that is unknown and
     * during the other work.
     */
    Load(release: IDotNetRelease, progressed: (percent: number | null) => void): Promise<readonly IDotNetFile[]>;
}