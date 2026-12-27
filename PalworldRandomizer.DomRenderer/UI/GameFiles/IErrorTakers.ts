/** What takes the errors that the host of the game files meets. */
export interface IErrorTakers {
    /** Logs an error from which the app goes on by itself. */
    readonly Log: (error: unknown) => void;

    /** Logs an error and shows it to the user, who asked for what failed. */
    readonly Show: (error: unknown) => void;
}