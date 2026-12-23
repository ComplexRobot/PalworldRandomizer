import { DotNetSetupError } from "./DotNetSetupError.ts";

/** A download of .NET as Microsoft's list of releases gives it. */
interface IRuntimeDownload {
    /** The address of the archive. */
    readonly Address: string;

    /** The SHA-512 hash of the archive, in hexadecimal digits. */
    readonly Hash: string;
}

/** The member of the value, or undefined when the value is no object or lacks it. */
function Member(value: unknown, name: string): unknown {
    return typeof value === "object" && value !== null ? Reflect.get(value, name) : undefined;
}

/** The items of the member of the value, none when it is no list. */
function Items(value: unknown, name: string): readonly unknown[] {
    const items = Member(value, name);
    return Array.isArray(items) ? items : [];
}

/**
 * The archive with the runtime of the newest patch for the system, from the text of the file releases.json that
 * Microsoft publishes for each version of .NET. Throws a DotNetSetupError when the text names none.
 */
export function NewestRuntime(releases: string, runtimeId: string): IRuntimeDownload {
    let list: unknown;

    try {
        list = JSON.parse(releases);
    } catch (error: unknown) {
        throw new DotNetSetupError("BadAnswer", error);
    }

    const version = Member(list, "latest-runtime");
    const runtime = Items(list, "releases").map(release => Member(release, "runtime"))
        .find(candidate => Member(candidate, "version") === version);
    const name = `dotnet-runtime-${runtimeId}.tar.gz`;
    const file = Items(runtime, "files").find(candidate => Member(candidate, "name") === name);
    const address = Member(file, "url");
    const hash = Member(file, "hash");

    if (typeof address !== "string" || typeof hash !== "string") {
        throw new DotNetSetupError("BadAnswer", `The list of releases has no ${name} for ${String(version)}`);
    }

    return { Address: address, Hash: hash };
}