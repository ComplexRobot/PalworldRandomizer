/** What follows the saving of changes. */
export interface ISaveListener {
    /** Takes the error of changes that were not saved. */
    Fail(error: unknown): void;

    /** Learns that every change so far is saved, also one that failed before. */
    Succeed(): void;
}