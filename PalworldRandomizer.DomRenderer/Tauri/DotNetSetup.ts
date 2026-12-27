import type { DotNetState } from "../UI/Host/DotNetState.js";
import type { IDotNetSetup } from "../UI/Host/IDotNetSetup.js";
import { CompareVersions } from "./CompareVersions.ts";
import { DotNetSetupError } from "./DotNetSetupError.ts";
import { DotNetVersion } from "./DotNetVersion.ts";
import type { IDotNetCandidate } from "./IDotNetCandidate.js";
import type { IDotNetFolders } from "./IDotNetFolders.js";
import type { IDotNetServer } from "./IDotNetServer.js";
import type { IDotNetSource } from "./IDotNetSource.js";
import type { IInstalledDotNet } from "./IInstalledDotNet.js";

/** Finds .NET for the app's program, and installs it when no other one fits. */
export class DotNetSetup implements IDotNetSetup, IDotNetSource {
    /** The folders with a .NET that the app installed. */
    private readonly _folders: IDotNetFolders;

    /** Offers .NET. */
    private readonly _server: IDotNetServer;

    /** Opens the page of the address in the user's browser. */
    private readonly _openPage: (address: string) => Promise<void>;

    /** Takes each error for a developer. */
    private readonly _logError: (error: unknown) => void;

    /** The marks of each .NET of the app that is damaged, cannot be read or does not work with the launcher. */
    private readonly _unfit = new Set<string>();

    /**
     * The versions that the app does not install again before the user asks for another try: those that it installed,
     * and those of each whole .NET that the launcher cannot use.
     */
    private readonly _useless = new Set<string>();

    /** The present state of the installation, or null before it starts. */
    private _state: DotNetState | null = null;

    /** What takes each state of the installation. */
    private readonly _watchers = new Set<(state: DotNetState) => void>();

    /** Ends the wait for another try, or null before the first one. */
    private _retry: (() => void) | null = null;

    /** The address of Microsoft's page for downloading .NET. */
    public readonly DownloadPage = `https://dotnet.microsoft.com/download/dotnet/${DotNetVersion}`;

    /** Takes the folders, the server, what opens a page of the web and what logs an error. */
    public constructor(folders: IDotNetFolders, server: IDotNetServer,
        openPage: (address: string) => Promise<void>, logError: (error: unknown) => void) {
        this._folders = folders;
        this._server = server;
        this._openPage = openPage;
        this._logError = logError;
    }

    /**
     * Hands the callback each state of the installation until the returned call, and the present one now when the
     * installation started before.
     */
    public Watch(changed: (state: DotNetState) => void): () => void {
        this._watchers.add(changed);

        if (this._state !== null) {
            changed(this._state);
        }

        return () => {
            this._watchers.delete(changed);
        };
    }

    /** Looks for .NET again after the installation failed, and installs it when it finds none. */
    public Retry(): void {
        this._retry?.();
    }

    /** Opens Microsoft's page for downloading .NET in the user's browser. Logs why that failed. */
    public OpenDownloadPage(): void {
        this._openPage(this.DownloadPage).catch(this._logError);
    }

    /**
     * Each .NET to try, in the order to try them: those that the app installed before, the newest first, and then the
     * one that the launcher of the program finds by itself. When a caller asks for one more, the app installs .NET and
     * gives that. After a failed installation, which includes a new .NET that does not work, they start over once the
     * user asks for another try, because the user may have installed .NET by hand meanwhile.
     */
    public async *Candidates(): AsyncGenerator<IDotNetCandidate, never> {
        for (;;) {
            const installed = await this.Installed();

            for (const dotNet of installed.filter(candidate => !this._unfit.has(candidate.Mark))) {
                yield* this.Try(dotNet);
            }

            yield { Installed: null, Unneeded: [...this._unfit] };
            yield* this.Install();
        }
    }

    /** Notes that the program runs on the last .NET. Tells it when the user saw an installation. */
    public Fits(): void {
        if (this._state !== null) {
            this.Change({ Kind: "Installed" });
        }
    }

    /** Notes that the program did not start or that it ended. Tells it when the user saw an installation. */
    public Fails(): void {
        if (this._state !== null) {
            this.Change({ Kind: "ProgramFailed" });
        }
    }

    /** Whether the app installed the .NET and a file of it is missing or changed since. Leaves a damaged one out. */
    public async IsDamaged(dotNet: IDotNetCandidate): Promise<boolean> {
        const installed = dotNet.Installed;
        const damage = installed === null ? null : await this._folders.DamageOf(installed);

        if (installed === null || damage === null) {
            return false;
        }

        this.LeaveOut(installed, `is damaged: ${damage}`);
        return true;
    }

    /**
     * Each .NET that the app installed. Leaves out those that cannot be read, and logs why when none can, because the
     * folder around them cannot be read.
     */
    private async Installed(): Promise<readonly IInstalledDotNet[]> {
        try {
            const installed = await this._folders.Complete();
            installed.forEach(dotNet => {
                if (dotNet.Fault !== undefined) {
                    this.LeaveOut(dotNet, `cannot be read: ${dotNet.Fault}`);
                }
            });
            return installed;
        } catch (error: unknown) {
            this._logError(error);
            return [];
        }
    }

    /** Gives the .NET to no later caller, and logs what is wrong with it the first time. */
    private LeaveOut(dotNet: IInstalledDotNet, fault: string): void {
        if (!this._unfit.has(dotNet.Mark)) {
            this._logError(`The .NET in ${dotNet.Path} ${fault}`);
            this._unfit.add(dotNet.Mark);
        }
    }

    /**
     * Gives the .NET with the marks of those that are older or do not work. Notes that it does not work itself when the
     * caller asks for one more.
     */
    private async *Try(installed: IInstalledDotNet): AsyncGenerator<IDotNetCandidate, void> {
        const older = (await this.Installed())
            .filter(present => CompareVersions(present.Version, installed.Version) < 0).map(present => present.Mark);
        const dotNet: IDotNetCandidate = { Installed: installed, Unneeded: [...new Set([...this._unfit, ...older])] };
        yield dotNet;

        if (!this._unfit.has(installed.Mark) && !await this.IsDamaged(dotNet)) {
            this._unfit.add(installed.Mark);
            this._useless.add(installed.Version);
        }
    }

    /** Installs .NET and gives it. After a failure, waits until the user asks for another try. */
    private async *Install(): AsyncGenerator<IDotNetCandidate, void> {
        this.Progress(null);

        try {
            yield* this.Try(await this.Download());
        } catch (error: unknown) {
            if (!(error instanceof DotNetSetupError)) {
                throw error;
            }

            await this.Fail(error);
        }
    }

    /**
     * Installs the newest patch. Throws a DotNetSetupError when that fails, and also when the server offers nothing
     * newer than a .NET that does not work.
     */
    private async Download(): Promise<IInstalledDotNet> {
        const release = await this._server.Newest();

        if ([...this._useless].some(version => CompareVersions(version, release.Version) >= 0)) {
            throw new DotNetSetupError("Unusable", `.NET ${release.Version} was installed and does not work.`);
        }

        const files = await this._server.Load(release, percent => {
            this.Progress(percent);
        });
        const installed = await this._folders.Add(files);
        this._useless.add(release.Version);
        return installed;
    }

    /** Tells the user about the failure and waits until the user asks for another try. */
    private async Fail(error: DotNetSetupError): Promise<void> {
        this._logError(error);
        await new Promise<void>(resolve => {
            this._retry = resolve;
            this.Change({ Kind: "Failed", Reason: error.Reason });
        });
        this._useless.clear();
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
        this._watchers.forEach(changed => {
            changed(state);
        });
    }
}