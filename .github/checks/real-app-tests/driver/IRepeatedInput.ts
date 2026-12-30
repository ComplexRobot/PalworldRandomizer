/** Input to a dialog of the system, which can get lost until the dialog takes keys. */
export interface IRepeatedInput {
    /** What has to come of it, as a failure names it. */
    readonly What: string;

    /** Sends the input. */
    Send(): Promise<void>;

    /** Whether the input had its effect. */
    HasWorked(): boolean;

    /** The milliseconds after which the input counts as lost. One that is only late acts twice with a repetition. */
    readonly Limit: number;
}