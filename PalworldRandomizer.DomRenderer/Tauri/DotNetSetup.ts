import { ErrorText } from "../Renderer/ErrorText.ts";
import type { DotNetState } from "../UI/Host/DotNetState.js";
import type { IDotNetSetup } from "../UI/Host/IDotNetSetup.js";
import { DotNetSetupError } from "./DotNetSetupError.ts";
import type { IDotNetFile } from "./IDotNetFile.js";
import type { IDotNetFolders } from "./IDotNetFolders.js";

/**
 * Downloads the files of .NET and tells the part that arrived, in percent, or null while that is unknown. Throws a
 * DotNetSetupError when the download fails.
 */
export type DotNetDownload = (progressed: (percent: number | null) => void) => Promise<readonly IDotNetFile[]>;

/** Finds .NET for the app's program, and installs it when no other one fits. */
export class DotNetSetup implements IDotNetSetup {
    /** The folders with a .NET that the app installed. */
    private readonly _folders: IDotNetFolders;

    /** Downloads .NET. */
    private readonly _download: DotNetDownload;

    /** Takes the text of each error for a developer. */
    private readonly _log: (text: string) => void;

    /** The present state of the installation, or null before it starts. */
    private _state: DotNetState | null = null;

    /** Takes each state of the installation, or null when nothing does. */
    private _changed: ((state: DotNetState) => void) | null = null;

    /** Ends the wait for another try, or null before the first one. */
    private _retry: (() => void) | null = null;

    /** Installs what the download brings into a new one of the folders. */
    public constructor(folders: IDotNetFolders, download: DotNetDownload, log: (text: string) => void) {
        this._folders = folders;
        this._download = download;
        this._log = log;
    }

    /** Hands the callback each state of the installation from now on, and the present one when it started before. */
    public Watch(changed: (state: DotNetState) => void): void {
        this._changed = changed;

        if (this._state !== null) {
            changed(this._state);
        }
    }

    /** Tries the installation again after it failed. */
    public Retry(): void {
        this._retry?.();
    }

    /**
     * The whole paths of the folders to try for .NET, in their order: null for the places in which the launcher of a
     * .NET program looks by itself, then each that the app installed before. When a caller asks for one more, the app
     * installs .NET and gives its folder as the last one.
     */
    public async *Candidates(): AsyncGenerator<string | null, void> {
        yield null;
        yield* await this._folders.Complete();
        yield await this.Install();
    }

    /** Installs .NET and returns its folder. After a failure, waits until the user asks for another try. */
    private async Install(): Promise<string> {
        this.Change({ Kind: "Installing", Percent: null });

        try {
            const files = await this._download(percent => {
                this.Progress(percent);
            });
            const folder = await this._folders.Add(files);
            this.Change({ Kind: "Installed" });
            return folder;
        } catch (error: unknown) {
            if (!(error instanceof DotNetSetupError)) {
                throw error;
            }

            await this.Fail(error);
        }

        return this.Install();
    }

    /** Tells the user about the failure and waits until the user asks for another try. */
    private async Fail(error: DotNetSetupError): Promise<void> {
        this._log(ErrorText(error));
        await new Promise<void>(resolve => {
            this._retry = resolve;
            this.Change({ Kind: "Failed", Reason: error.Reason });
        });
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