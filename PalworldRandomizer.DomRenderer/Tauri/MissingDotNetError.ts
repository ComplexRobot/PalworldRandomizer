/** The error of a start of the app's program for which its launcher found no fitting .NET. */
export class MissingDotNetError extends Error {
    /** Says so. */
    public constructor() {
        super("The launcher of the app's program found no fitting .NET.");
    }
}