import { SettingsName } from "../../../../PalworldRandomizer.DomRenderer/UI/Settings/SettingsName.ts";
import { App } from "./App.ts";
import type { CheckTry } from "./CheckTry.ts";
import type { ISharedApp } from "./ISharedApp.ts";
import type { LateFailures } from "./LateFailures.ts";
import type { RunningApp } from "./RunningApp.ts";
import type { Stage } from "./Stage.ts";
import type { UserData } from "./UserData.ts";
import { WaitForUse } from "./WaitForUse.ts";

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

    /** The tries of the checks that shared the app so far. What goes wrong in the app can come from each of them. */
    readonly Tries: Set<CheckTry>;
}

/** What of the window has to be as it was at the start before another check gets the app, and what may cover it. */
async function RestingState(app: RunningApp): Promise<string> {
    const state = app.State;
    const { Left: left, Top: top, Width: width, Height: height, IsActive: isActive, IsMaximized: isMaximized } = state;
    return JSON.stringify([left, top, width, height, isActive, isMaximized, state.PopUpCount, state.Dialogs.length,
        await app.WindowsAbove()]);
}

/** Whether the app runs and has the window that it had at its start. */
async function IsAsAtStart(app: IOpenApp): Promise<boolean> {
    if (app.Running.HasEnded) {
        return false;
    }

    await app.Running.Settle();
    return await RestingState(app.Running) === app.Start;
}

/** Whether the settings of the user name the files of the game that the user chose at first. */
function HasGameFiles(user: UserData): boolean {
    const settings = user.Settings(SettingsName);
    return Object.entries(user.GamePaths).every(([name, path]) => settings[name] === path);
}

/** Loads the page again for a user who chose the files of the game. A page with other files opens Setup. */
async function LoadAnew(app: App, { Running: running, User: user }: IOpenApp): Promise<void> {
    await running.EndRequests();
    user.KeepSettings(SettingsName, user.GamePaths);
    const [shows, answers] = [running.PhaseCount("UIShown"), running.PhaseCount("AppAnswered")];
    await running.Evaluate("setTimeout(() => { location.reload(); }); return '';");
    await running.Phase("UIShown", shows + 1);
    await WaitForUse(app, running, answers + 1);
    await running.WatchRequests();
}

/**
 * An app that several checks use one after another, because a start takes longer than a new page. A check gets a new
 * app instead when the one before left another window.
 */
export class SharedApp implements ISharedApp {
    /** Opens a stage for an app. */
    private readonly _openStage: () => Stage;

    /** Takes what went wrong in the app. */
    private readonly _late: LateFailures;

    /** The app, or null while none runs. */
    private _app: IOpenApp | null = null;

    /** What the error log may hold because of the last check. */
    private _loggedErrors: readonly string[] = [];

    /** The number of starts so far. */
    private _startCount = 0;

    /** Starts no app yet. */
    public constructor(openStage: () => Stage, late: LateFailures) {
        this._openStage = openStage;
        this._late = late;
    }

    /** Whether an app runs that the next check can share. */
    public get IsOpen(): boolean {
        return this._app !== null;
    }

    /** How often the app started. */
    public get StartCount(): number {
        return this._startCount;
    }

    /** What the app told and got last, for the text of a failure. */
    public get History(): string {
        return this._app?.Stage.History ?? "";
    }

    /** The windows of other programs that cover the app, for the text of a failure. */
    public async WindowsAbove(): Promise<string> {
        return await this._app?.Stage.WindowsAbove() ?? "";
    }

    /** ISharedApp. */
    public async NewPage(): Promise<App> {
        const open = this._app;
        await this.TakeProblems(this._loggedErrors);

        if (open === null || open.Stage.IsSaved || !await IsAsAtStart(open)) {
            await this.Close();
            return this.StartNew();
        }

        this.NoteUse(open);
        const app = new App(open.Running);
        await LoadAnew(app, open);

        // The page before can save the files of the check before in the moment in which it ends.
        if (!HasGameFiles(open.User)) {
            await LoadAnew(app, open);
        }

        return app;
    }

    /**
     * Looks what went wrong in the app since the last call, which is a failed try of each check that shared it. The log
     * may hold these texts because of the last check, and those of the check before, because the app can write late.
     */
    public async TakeProblems(loggedErrors: readonly string[] = []): Promise<void> {
        const expected = [...this._loggedErrors, ...loggedErrors];
        this._loggedErrors = loggedErrors;
        const problems = this._app?.Stage.Problems(expected) ?? [];

        if (this._app !== null && problems.length > 0) {
            this.Add(this._app, problems);
            await this.SaveState();
        }
    }

    /** Saves the state of the app, if one runs, unless an earlier failed try did so. */
    public async SaveState(): Promise<void> {
        await this._app?.Stage.SaveState();
    }

    /** ISharedApp. */
    public async Close(): Promise<void> {
        const open = this._app;
        this._app = null;

        if (open !== null) {
            this.Add(open, await open.Stage.Close(this._loggedErrors));
        }
    }

    /** Makes each problem a failed try of the checks that shared the app. */
    private Add(app: IOpenApp, problems: readonly string[]): void {
        problems.forEach(problem => {
            this._late.Add([...app.Tries], problem);
        });
    }

    /** Notes that the check that runs now shares the app. */
    private NoteUse(app: IOpenApp): void {
        if (this._late.Current !== undefined) {
            app.Tries.add(this._late.Current);
        }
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
            await WaitForUse(app, running);
            await running.WatchRequests();
            this._app = { Running: running, User: user, Stage: stage, Start: await RestingState(running),
                Tries: new Set() };
            this.NoteUse(this._app);
            return app;
        } catch (error: unknown) {
            const history = stage.History;
            await stage.SaveState();
            await stage.Close();
            throw new Error(`the start of the app that the checks share: ${history}`, { cause: error });
        }
    }
}