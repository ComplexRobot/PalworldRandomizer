/** What the server does with the files of the app in place of sending them. Each pattern is one for the file name. */
export interface IServerFaults {
    /** The files that the server answers with 404. */
    readonly Refused?: RegExp;

    /** The files that the server sends only after Publication.Release. */
    readonly Held?: RegExp;

    /** Whether the server holds back the last assembly of .NET that the page asks for. */
    readonly HoldsLastAssembly?: boolean;

    /** The files after whose first half the connection breaks. */
    readonly Broken?: RegExp;

    /** Whether the script of the service worker answers no request, so that it isolates no page. */
    readonly IdleWorker?: boolean;
}