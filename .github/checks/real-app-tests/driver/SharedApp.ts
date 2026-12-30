import { App } from "./App.ts";
import type { ISharedApp } from "./ISharedApp.ts";
import type { IWindowState } from "./IWindowState.ts";
import type { RunningApp } from "./RunningApp.ts";
import type { Stage } from "./Stage.ts";
import type { UserData } from "./UserData.ts";
import { WaitForUse } from "./WaitForUse.ts";

/** The settings file with the paths of the two files of the game. */
const _settings = "Setup.json";

/** The app with the stage on which it runs and the window that it had at its start. */
interface IOpenApp {
    /** The app. */
    readonly Running: RunningApp;

    /** The user of the app. */
    readonly User: UserData;

    /** What ends the app. */
    readonly Stage: Stage;

    /** The window after the start. */
    readonly Start: string;
}

/** What of a window has to be as it was at the start before another check gets the app. */
function RestingState(state: IWindowState): string {
    const { Left: left, Top: top, Width: width, Height: height, IsActive: isActive, IsMaximized: isMaximized } = state;
    return JSON.stringify([left, top, width, height, isActive, isMaximized, state.PopUpCount, state.Dialogs.length]);
}

/** Loads the page of the app again, and returns once it shows. */
async function Reload(app: RunningApp): Promise<void> {
    await app.EndRequests();
    const count = app.PhaseCount("UIShown");
    await app.Evaluate("setTimeout(() => { location.reload(); }); return '';");
    await app.Phase("UIShown", count + 1);
    // Settings that the page before had not saved yet can make another reload necessary.
    await app.WatchRequests();
}

/** Whether the settings on the disk name the files of the user, whatever else they hold. */
function HasOwnFiles(user: UserData): boolean {
    const settings = user.Settings(_settings);
    return Object.entries(user.GamePaths).every(([name, path]) => settings[name] === path);
}

/** Waits until the app handled everything so far, and gives how it ended when it did so by an error. */
async function EndOf(app: RunningApp): Promise<string> {
    const { Process: process } = app;

    if (process.exitCode === null && process.signalCode === null) {
        await app.Settle().catch(() => null);
    }

    return process.signalCode === null && (process.exitCode ?? 0) === 0 ? "" : `The app ${app.EndInWords()}.`;
}

/** Whether the app runs and has the window that it had at its start. */
async function IsAsAtStart(app: IOpenApp): Promise<boolean> {
    if (app.Running.Process.exitCode !== null || app.Running.Process.signalCode !== null) {
        return false;
    }

    await app.Running.Settle();
    return RestingState(app.Running.State) === app.Start;
}

/**
 * An app that several checks use one after another, because a start takes longer than a new page. A check gets a new
 * app instead when the one before left another window.
 */
export class SharedApp implements ISharedApp {
    /** Opens a stage for an app. */
    private readonly _openStage: () => Stage;

    /** The app, or null while none runs. */
    private _app: IOpenApp | null = null;

    /** What apps before this one logged without a check that read it. */
    private _unreadLog = "";

    /** The number of starts so far. */
    private _startCount = 0;

    /** Starts no app yet. */
    public constructor(openStage: () => Stage) {
        this._openStage = openStage;
    }

    /** How often the app started. */
    public get StartCount(): number {
        return this._startCount;
    }

    /** What the app told and got last, for the text of a failure. */
    public get History(): string {
        return this._app?.Stage.History ?? "";
    }

    /**
     * Gives what the apps logged since the last call without a check that read it, once the app handled everything that
     * the check did. An app that ended by an error since then counts as such an error. A check may close it.
     */
    public async TakeUnreadLog(): Promise<string> {
        const end = this._app === null ? "" : await EndOf(this._app.Running);
        const log = `${this._unreadLog}${this._app?.User.TakeUnreadLog() ?? ""}${end}`;
        this._unreadLog = "";
        return log;
    }

    /** ISharedApp. */
    public async NewPage(): Promise<App> {
        const open = this._app;

        if (open === null || !await IsAsAtStart(open)) {
            await this.Close();
            return this.StartNew();
        }

        // A page that starts with other files than those of the user opens Setup. The page before can save its own
        // files until it is gone, and the next one then may have read them.
        do {
            open.User.KeepSettings(_settings, open.User.GamePaths);
            await Reload(open.Running);
        } while (!HasOwnFiles(open.User));

        const app = new App(open.Running);
        await WaitForUse(app);
        return app;
    }

    /** ISharedApp. */
    public async Close(): Promise<void> {
        const stage = this._app?.Stage;
        this._app = null;
        await stage?.Close();
        this._unreadLog += stage?.UnreadLog ?? "";
    }

    /** Starts the app. */
    private async StartNew(): Promise<App> {
        const stage = this._openStage();
        this._startCount++;

        try {
            const user = stage.NewUserWithFiles();
            const running = await stage.Launch(user);
            await running.Phase("UIShown");
            const app = new App(running);
            await WaitForUse(app);
            await running.WatchRequests();
            this._app = { Running: running, User: user, Stage: stage, Start: RestingState(running.State) };
            return app;
        } catch (error: unknown) {
            await stage.Close();
            throw error;
        }
    }
}