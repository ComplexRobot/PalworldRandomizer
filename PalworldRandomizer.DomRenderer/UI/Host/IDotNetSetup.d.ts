import type { DotNetState } from "./DotNetState.js";

/** The installation of .NET by a host whose user may lack it. */
export interface IDotNetSetup {
    /** The address of Microsoft's page for downloading .NET. */
    readonly DownloadPage: string;

    /**
     * Hands the callback each state of the installation until the returned call, and the present one now when the
     * installation started before. Any number of callbacks can watch at once.
     */
    Watch(changed: (state: DotNetState) => void): () => void;

    /** Looks for .NET again after the installation failed, and installs it when it finds none. */
    Retry(): void;

    /** Opens the page for downloading .NET in the user's browser. */
    OpenDownloadPage(): void;
}