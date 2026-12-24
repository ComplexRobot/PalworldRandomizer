/** The place that keeps the settings of the user, as one text. */
export interface ISettingsStorage {
    /** The saved text, or null when nothing is saved yet. */
    Read(): Promise<string | null>;

    /** Saves what the function makes of the saved text. No other copy of the app saves in between. */
    Change(change: (text: string | null) => string): Promise<void>;
}