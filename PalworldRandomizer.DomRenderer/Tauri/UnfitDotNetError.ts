/** The error of a start of the app's program for which its launcher found no .NET that works. */
export class UnfitDotNetError extends Error {
    /** Says so. */
    public constructor() {
        super("The launcher of the app's program found no .NET that works.");
    }
}