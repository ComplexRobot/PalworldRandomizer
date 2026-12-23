import type { DotNetState } from "./DotNetState.js";

/** The installation of .NET by a host whose user may lack it. */
export interface IDotNetSetup {
    /** The address of Microsoft's page for downloading .NET. */
    readonly DownloadPage: string;

    /** Hands the callback each state of the installation from now on, and the present one when it started before. */
    Watch(changed: (state: DotNetState) => void): void;

    /** Looks for .NET again after the installation failed, and installs it when it finds none. */
    Retry(): void;

    /** Opens the page for downloading .NET in the user's browser. */
    OpenDownloadPage(): void;
}