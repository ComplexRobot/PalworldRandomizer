/** What the app told since the last look, also what is gone again. */
export interface IToldTexts {
    /** Each text of the status of the game files. */
    Statuses: string[];

    /** The title and the text of each toast. */
    Toasts: (readonly [string, string])[];
}