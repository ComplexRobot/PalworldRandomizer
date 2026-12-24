/**
 * A text file in the app's data folder that changes only as a whole: a draft beside it takes the new text and then its
 * place. While one copy of the app has the draft, no other one gets it.
 */
export interface IDraftedFile {
    /** The text of the file, or null when it is missing. */
    Read(): Promise<string | null>;

    /** Creates an empty draft. Returns false when one exists already. */
    TryDraft(): Promise<boolean>;

    /** Writes the text into the draft. */
    WriteDraft(text: string): Promise<void>;

    /** Puts the draft in the place of the file. */
    PutDraft(): Promise<void>;

    /** Removes the draft, if it exists. */
    DropDraft(): Promise<void>;
}