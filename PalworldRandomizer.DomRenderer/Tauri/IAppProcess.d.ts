/** The app's .NET process. */
export interface IAppProcess {
    /**
     * Settles once the process runs with whether it runs on a .NET that the app installed. Starts it when needed, and
     * rejects when it did not start.
     */
    RunsOnOwnDotNet(): Promise<boolean>;
}