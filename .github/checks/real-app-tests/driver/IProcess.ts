/** A process of the system. */
export interface IProcess {
    /** Its number. */
    readonly Id: number;

    /**
     * The name or the path of its program, or what the process does. On Windows, the kind of a process of WebView2
     * follows it.
     */
    readonly Name: string;
}