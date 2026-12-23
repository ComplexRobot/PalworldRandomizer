/** A patch of .NET as Microsoft's list of releases gives it for one system. */
export interface IDotNetRelease {
    /** The version, such as 11.0.2. */
    readonly Version: string;

    /** The address of the archive. */
    readonly Address: string;

    /** The SHA-512 hash of the archive, in hexadecimal digits. */
    readonly Hash: string;
}