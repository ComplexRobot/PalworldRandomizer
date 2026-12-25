/** The file of the app's program, which the host carries and the system can start only from a folder. */
export interface IProgramFile {
    /**
     * Writes the file when it is missing. Returns the whole path that the file of each other version of the app has or
     * had, which the app no longer needs.
     */
    Provide(): Promise<readonly string[]>;

    /** Removes the file, so that the next start writes it again. Logs why when that fails. */
    Remove(): Promise<void>;
}