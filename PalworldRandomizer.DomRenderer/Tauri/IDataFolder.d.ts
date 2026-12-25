/** The app's own data folder of the user. Each path is relative to it, with slashes. */
export interface IDataFolder {
    /** The whole path on the computer, as the system writes it. */
    Locate(path: string): Promise<string>;

    /** The names of the folders in the folder, none when it does not exist. */
    FoldersIn(path: string): Promise<readonly string[]>;

    /** Whether the path names a file or a folder. */
    Holds(path: string): Promise<boolean>;

    /** The milliseconds since the file or the folder changed. Throws when the system does not tell the time. */
    Age(path: string): Promise<number>;

    /** What the file holds. */
    Read(path: string): Promise<Uint8Array>;

    /**
     * Writes the file, in place of one that exists, and makes the folders above it that are missing. Throws a
     * FullDiskError when the disk is full, and another error when the write fails for another reason.
     */
    Write(path: string, data: Uint8Array): Promise<void>;

    /**
     * Adds the data to the end of the file. Makes a missing file, as one that the system can start, and the missing
     * folders above it.
     */
    Append(path: string, data: Uint8Array): Promise<void>;

    /** Gives the file the other path in the same folder, in place of a file that exists there. */
    Move(path: string, target: string): Promise<void>;

    /** Removes the file, or the folder with everything in it. */
    Remove(path: string): Promise<void>;
}