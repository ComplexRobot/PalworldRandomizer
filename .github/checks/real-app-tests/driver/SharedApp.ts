import { App } from "./App.ts";
import type { ISharedApp } from "./ISharedApp.ts";
import type { RunningApp } from "./RunningApp.ts";
import type { Stage } from "./Stage.ts";
import type { UserData } from "./UserData.ts";
import { WaitForUse } from "./WaitForUse.ts";

/** The settings file with the files of the game. */
const _setupFile = "Setup.json";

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

/** What of the window has to be as it was at the start before another check gets the app, and what may cover it. */
async function RestingState(app: RunningApp): Promise<string> {
    const state = app.State;
    const { Left: left, Top: top, Width: width, Height: height, IsActive: isActive, IsMaximized: isMaximized } = state;
    return JSON.stringify([left, top, width, height, isActive, isMaximized, state.PopUpCount, state.Dialogs.length,
        await app.WindowsAbove()]);
}

/** Whether the app runs and has the window that it had at its start. */
async function IsAsAtStart(app: IOpenApp): Promise<boolean> {
    if (app.Running.Process.exitCode !== null || app.Running.Process.signalCode !== null) {
        return false;
    }

    await app.Running.Settle();
    return await RestingState(app.Running) === app.Start;
}

/** Whether the settings of the user name the files of the game that the user chose at first. */
function HasGameFiles(user: UserData): boolean {
    const settings = user.Settings(_setupFile);
    return Object.entries(user.GamePaths).every(([name, path]) => settings[name] === path);
}

/** Loads the page again for a user who chose the files of the game. A page with other files opens Setup. */
async function LoadAnew(app: App, { Running: running, User: user }: IOpenApp): Promise<void> {
    user.KeepSettings(_setupFile, user.GamePaths);
    const [shows, answers] = [running.PhaseCount("UIShown"), running.PhaseCount("AppAnswered")];
    await running.Evaluate("setTimeout(() => { location.reload(); }); return '';");
    await running.Phase("UIShown", shows + 1);
    await WaitForUse(app, running, answers + 1);
}

/**
 * An app that several checks use one after another, because a start takes longer than a new page. A check gets a new
 * app instead when the one before left another window.
 */
export class SharedApp implements ISharedApp {
    /** Opens a stage for an app. */
    private readonly _openStage: () => Stage;

    /** Takes what went wrong in the app between two checks. */
    private readonly _takeProblem: (problem: string) => void;

    /** The app, or null while none runs. */
    private _app: IOpenApp | null = null;

    /** What the error log may hold because of the last check. */
    private _loggedErrors: readonly string[] = [];

    /** The number of starts so far. */
    private _startCount = 0;

    /** Starts no app yet. */
    public constructor(openStage: () => Stage, takeProblem: (problem: string) => void) {
        this._openStage = openStage;
        this._takeProblem = takeProblem;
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
        this._app?.Stage.Problems(this._loggedErrors).forEach(this._takeProblem);

        if (open === null || !await IsAsAtStart(open)) {
            await this.Close();
            return this.StartNew();
        }

        const app = new App(open.Running);
        await LoadAnew(app, open);

        // The page before can save the files of the check before in the moment in which it ends.
        if (!HasGameFiles(open.User)) {
            await LoadAnew(app, open);
        }

        return app;
    }

    /**
     * What went wrong in the app during a check, as Stage.Problems tells it. The log may hold these texts because of
     * the check, and those of the check before, because the app can write an entry late.
     */
    public Problems(loggedErrors: readonly string[] = []): readonly string[] {
        const expected = [...this._loggedErrors, ...loggedErrors];
        this._loggedErrors = loggedErrors;
        return this._app?.Stage.Problems(expected) ?? [];
    }

    /** ISharedApp. */
    public async Close(): Promise<void> {
        const stage = this._app?.Stage;
        this._app = null;
        (await stage?.Close(this._loggedErrors))?.forEach(this._takeProblem);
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
            this._app = { Running: running, User: user, Stage: stage, Start: await RestingState(running) };
            return app;
        } catch (error: unknown) {
            const history = stage.History;
            await stage.Close();
            throw new Error(`the start of the app that the checks share: ${history}`, { cause: error });
        }
    }
}