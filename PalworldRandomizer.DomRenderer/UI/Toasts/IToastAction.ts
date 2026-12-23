/** What a button of a toast does. */
export interface IToastAction {
    /** The text on the button. */
    readonly Name: string;

    /** Does it. */
    Run(): void;
}