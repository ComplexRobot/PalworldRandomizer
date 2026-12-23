import { ErrorText } from "../Renderer/ErrorText.ts";
import type { DotNetState } from "../UI/Host/DotNetState.js";
import { DotNetSetupError } from "./DotNetSetupError.ts";
import { DotNetVersion } from "./DotNetVersion.ts";
import type { IDotNetFolders } from "./IDotNetFolders.js";
import type { IDotNetServer } from "./IDotNetServer.js";
import type { IDotNetSource } from "./IDotNetSource.js";

/** Finds .NET for the app's program, and installs it when no other one fits. */
export class DotNetSetup implements IDotNetSource {
    /** The folders with a .NET that the app installed. */
    private readonly _folders: IDotNetFolders;

    /** Offers .NET. */
    private readonly _server: IDotNetServer;

    /** Opens the page of the address in the user's browser. */
    private readonly _openPage: (address: string) => Promise<void>;

    /** Takes the text of each error for a developer. */
    private readonly _log: (text: string) => void;

    /** The present state of the installation, or null before it starts. */
    private _state: DotNetState | null = null;

    /** Takes each state of the installation, or null when nothing does. */
    private _changed: ((state: DotNetState) => void) | null = null;

    /** Ends the wait for another try, or null before the first one. */
    private _retry: (() => void) | null = null;

    /** The address of Microsoft's page for downloading .NET. */
    public readonly DownloadPage = `https://dotnet.microsoft.com/download/dotnet/${DotNetVersion}`;

    /** Installs what the server offers into a new one of the folders. */
    public constructor(folders: IDotNetFolders, server: IDotNetServer,
        openPage: (address: string) => Promise<void>, log: (text: string) => void) {
        this._folders = folders;
        this._server = server;
        this._openPage = openPage;
        this._log = log;
    }

    /** Hands the callback each state of the installation from now on, and the present one when it started before. */
    public Watch(changed: (state: DotNetState) => void): void {
        this._changed = changed;

        if (this._state !== null) {
            changed(this._state);
        }
    }

    /** Looks for .NET again after the installation failed, and installs it when it finds none. */
    public Retry(): void {
        this._retry?.();
    }

    /** Opens Microsoft's page for downloading .NET in the user's browser. Logs why that failed. */
    public OpenDownloadPage(): void {
        this._openPage(this.DownloadPage).catch((error: unknown) => {
            this._log(ErrorText(error));
        });
    }

    /**
     * The whole paths of the folders to try for .NET, in their order: null for the places in which the launcher of a
     * .NET program looks by itself, then each that the app installed before. When a caller asks for one more, the app
     * installs .NET and gives its folder as the last one. After a failed installation the folders start over once the
     * user asks for another try, because the user may have installed .NET by hand meanwhile.
     */
    public async *Candidates(): AsyncGenerator<string | null, void> {
        let installed: string | null = null;

        while (installed === null) {
            yield null;
            yield* await this._folders.Complete();
            installed = await this.Install();
        }

        yield installed;
    }

    /** Notes that the program runs on the last one of the folders. Tells it when the user saw an installation. */
    public Fits(): void {
        if (this._state !== null) {
            this.Change({ Kind: "Installed" });
        }
    }

    /** Installs .NET and returns its folder, or null after a failure, once the user asks for another try. */
    private async Install(): Promise<string | null> {
        this.Progress(null);

        try {
            const release = await this._server.Newest();
            const files = await this._server.Load(release, percent => {
                this.Progress(percent);
            });
            return await this._folders.Add(files);
        } catch (error: unknown) {
            if (!(error instanceof DotNetSetupError)) {
                throw error;
            }

            await this.Fail(error);
            return null;
        }
    }

    /** Tells the user about the failure and waits until the user asks for another try. */
    private async Fail(error: DotNetSetupError): Promise<void> {
        this._log(ErrorText(error));
        await new Promise<void>(resolve => {
            this._retry = resolve;
            this.Change({ Kind: "Failed", Reason: error.Reason });
        });
        this.Progress(null);
    }

    /** Tells the part that arrived when it differs from the one told before. */
    private Progress(percent: number | null): void {
        if (this._state?.Kind !== "Installing" || this._state.Percent !== percent) {
            this.Change({ Kind: "Installing", Percent: percent });
        }
    }

    /** Keeps the state and tells it. */
    private Change(state: DotNetState): void {
        this._state = state;
        this._changed?.(state);
    }
}