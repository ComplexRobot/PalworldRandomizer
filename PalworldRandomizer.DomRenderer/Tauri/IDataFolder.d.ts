/** The app's own data folder of the user. Each path is relative to it, with slashes. */
export interface IDataFolder {
    /** The whole path on the computer, as the system writes it. */
    Locate(path: string): Promise<string>;

    /** The names of the folders in the folder, none when it does not exist. */
    FoldersIn(path: string): Promise<readonly string[]>;

    /** Whether the path names a file or a folder. */
    Holds(path: string): Promise<boolean>;

    /** The milliseconds since the file or the folder changed. */
    Age(path: string): Promise<number>;

    /** What the file holds. */
    Read(path: string): Promise<Uint8Array>;

    /** Writes the file, in place of one that exists, and makes the folders above it that are missing. */
    Write(path: string, data: Uint8Array): Promise<void>;

    /** Removes the folder with everything in it. */
    Remove(path: string): Promise<void>;
}