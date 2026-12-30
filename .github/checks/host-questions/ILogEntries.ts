/** The entries that the error log of a start can hold, each as the texts that it holds. */
export interface ILogEntries {
    /** Those that it has to hold. */
    readonly Expected: readonly (readonly string[])[];

    /** Those that it may hold, because another program on the computer brings them about by chance. */
    readonly Possible: readonly (readonly string[])[];
}