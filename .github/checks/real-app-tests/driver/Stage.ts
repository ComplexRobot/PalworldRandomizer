import { mkdirSync, mkdtempSync, realpathSync, writeFileSync } from "node:fs";
import { rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import Path from "node:path";
import { SettingsName } from "../../../../PalworldRandomizer.DomRenderer/UI/Settings/SettingsName.ts";
import { Within } from "../../host-questions/Within.ts";
import { App } from "./App.ts";
import type { IAppStart } from "./IAppStart.ts";
import type { IDragSource } from "./IDragSource.ts";
import type { IMachine } from "./IMachine.ts";
import { InWords } from "./InWords.ts";
import type { ISharedApp } from "./ISharedApp.ts";
import { Limits } from "./Limits.ts";
import { MadeUpFiles } from "./MadeUpFiles.ts";
import type { RunningApp } from "./RunningApp.ts";
import { UserData } from "./UserData.ts";
import { WaitForUse } from "./WaitForUse.ts";

/** Waits for the end of the app when it crashes now, and gives why that did not come, or null. */
async function EndOfCrash(app: RunningApp): Promise<string | null> {
    try {
        if (!app.HasEnded && await app.IsCrashing()) {
            await Within("the end of an app that crashed", app.Ended, Limits.Load);
        }

        return null;
    } catch (error: unknown) {
        return InWords(error);
    }
}

/** What a check gets: users with folders of their own and starts of the app. Everything that it starts ends with it. */
export class Stage {
    /** The machine with the screen. */
    private readonly _machine: IMachine;

    /** Whether the apps get no input. */
    private readonly _isApart: boolean;

    /** The app that the checks with input share, or null where nothing shares one. */
    private readonly _shared: ISharedApp | null;

    /** The folder with the made-up files of the game. */
    private readonly _madeUpFiles: string;

    /** The folder of the check. */
    private readonly _folder = realpathSync.native(mkdtempSync(Path.join(tmpdir(), "real-app-")));

    /** The apps that the check started. */
    private readonly _apps: RunningApp[] = [];

    /** How often the check started the app, a start that failed included. */
    private _startCount = 0;

    /** The users. */
    private readonly _users: UserData[] = [];

    /** What of the apps Problems looked at. */
    private readonly _seen = new Set<string>();

    /** The entries of the error logs at the time at which the state of the apps was saved, or null before that. */
    private _entriesAtSave: readonly string[] | null = null;

    /** Why the check sent input again that a window drag or a dialog of the system lost, once for each time. */
    private readonly _repeats: string[] = [];

    /** Opens the stage of one try of a check. */
    public constructor(machine: IMachine, madeUpFiles: string, isApart: boolean, shared: ISharedApp | null = null) {
        this._machine = machine;
        this._madeUpFiles = madeUpFiles;
        this._isApart = isApart;
        this._shared = shared;
    }

    /** The window of another program. */
    public get Source(): IDragSource {
        return this._machine.Source;
    }

    /** Why the check sent input again that a window drag or a dialog of the system lost, once for each time. */
    public get RepeatedInputs(): readonly string[] {
        return this._repeats;
    }

    /** How often the check started the app, a start that failed included. */
    public get StartCount(): number {
        return this._startCount;
    }

    /** Whether the state of the apps was saved, which stopped them for a while. Then no other check can use them. */
    public get IsSaved(): boolean {
        return this._entriesAtSave !== null;
    }

    /** What the apps of the check told and got last, for the text of a failure. */
    public get History(): string {
        return this._apps.map(app => app.History).join("\n\n");
    }

    /** The windows of other programs that cover the apps of the check, for the text of a failure. */
    public async WindowsAbove(): Promise<string> {
        const above = await Promise.all(this._apps.filter(app => !app.HasEnded).map(app =>
            app.WindowsAbove().catch((error: unknown) => `not known: ${InWords(error)}`)));
        return above.join("");
    }

    /** Counts an input that the check sends again, and tells what was wrong with the last one. */
    public CountRepeat(problem: unknown): void {
        this._repeats.push(String(problem).split("\n")[0] ?? "");
        console.log(`Repeats an input: ${String(problem)}\n${this.History}`);
    }

    /** The path of the made-up file of the name. */
    public MadeUpFile(name: string): string {
        return Path.join(this._madeUpFiles, name);
    }

    /** The path of a file that is no file of the game. */
    public OtherFile(): string {
        const file = Path.join(this._folder, "Other.unknown");
        writeFileSync(file, "Other");
        return file;
    }

    /**
     * A new user, whose folder with the files of the game holds a valid archive and a valid mapping file. A check can
     * type the name of the folder.
     */
    public NewUser(gameFolder = "Game files"): UserData {
        const home = Path.join(this._folder, `User ${String(this._users.length + 1)}`);
        mkdirSync(home);
        const user = new UserData(home, gameFolder);
        this._users.push(user);
        user.PutGameFile("Archive", this.MadeUpFile(MadeUpFiles.Archive));
        user.PutGameFile("Mappings", this.MadeUpFile(MadeUpFiles.Mappings));
        return user;
    }

    /**
     * A user who chose both files of the game at an earlier start, and nothing else. No character set but Unicode has
     * all letters of the name of the folder, which the page, the host and the .NET program hand to each other.
     */
    public NewUserWithFiles(): UserData {
        const user = this.NewUser("Spiele für 游戏");
        user.KeepSettings(SettingsName, user.GamePaths);
        return user;
    }

    /** Starts the app for the user, and returns before its page shows. */
    public async Launch(user: UserData, variables: Readonly<Record<string, string>> = {},
        { IsHidden: isHidden = false, MustOpenInFront: mustOpenInFront = false,
            IsUncoveredLater: isUncoveredLater = false }: Partial<Pick<IAppStart,
            "IsHidden" | "MustOpenInFront" | "IsUncoveredLater">> = {}): Promise<RunningApp> {
        await this._shared?.Close();
        const start = { User: user, Variables: variables, IsHidden: isHidden, MustOpenInFront: mustOpenInFront,
            IsUncoveredLater: isUncoveredLater, SaveFailed: (app: RunningApp) => this.SaveState(app) };
        this._startCount++;
        const app = await (this._isApart ? this._machine.StartApart(start) : this._machine.Start(start));
        this._apps.push(app);
        return app;
    }

    /** Uncovers the window of an app that Launch started with IsUncoveredLater. */
    public async Uncover(running: RunningApp): Promise<void> {
        await this._machine.Uncover(running);
    }

    /** Starts the app for the user, and returns once the user can use it. */
    public async Start(user: UserData): Promise<App> {
        return this.Use(await this.Launch(user));
    }

    /** Returns once the user can use the app that Launch started. */
    public async Use(running: RunningApp): Promise<App> {
        await running.Phase("UIShown");
        const app = new App(running);

        if (!this._isApart) {
            await WaitForUse(app, running);
        }

        return app;
    }

    /**
     * An app with a page that no check used yet, whose user chose both files of the game before and nothing else.
     */
    public NewPage(): Promise<App> {
        if (this._shared === null) {
            throw new Error("Nothing shares an app here. Start one.");
        }

        return this._shared.NewPage();
    }

    /** Saves the state of the apps of the check and of those that start, unless an earlier failed try did so. */
    public async SaveState(...starting: readonly RunningApp[]): Promise<void> {
        const entries = this.LoggedEntries();
        const apps = [...this._apps, ...starting];

        if (await this._machine.StateSaver.Save(apps, this._users, this._machine.ScreenOutput)) {
            this._entriesAtSave = entries;
        }
    }

    /**
     * What went wrong in the apps since the last call: each entry of an error log that holds none of the texts, and
     * each app that ended by itself. An entry that comes after the state of the apps was saved does not count. A
     * debugger then stops their processes one by one, and the app can say that its page does not respond.
     */
    public Problems(loggedErrors: readonly string[]): readonly string[] {
        const entries = this._entriesAtSave ?? this.LoggedEntries();
        const ends = this._apps.map(app => app.EndProblem).filter(problem => problem !== null);
        const [newEntries = [], newEnds = []] = [entries, ends].map(texts =>
            texts.filter(text => !this._seen.has(text)));
        [...newEntries, ...newEnds].forEach(text => this._seen.add(text));
        return [...newEntries.filter(entry => !loggedErrors.some(text => entry.includes(text))).map(entry =>
            `the app wrote into its error log: ${entry}`), ...newEnds];
    }

    /**
     * Ends each app of the check, gives what Problems gives before and after that with each app that nobody could end,
     * and has the folder of the check removed. Saves the state of the apps before that when something went wrong. An
     * app that crashes now ends by itself first, because a kill would hide the crash and cut its report off.
     */
    public async Close(loggedErrors: readonly string[] = []): Promise<readonly string[]> {
        const stuckCrashes = await Promise.all(this._apps.map(EndOfCrash));
        const early = [...stuckCrashes.filter(problem => problem !== null), ...this.Problems(loggedErrors)];

        if (early.length > 0) {
            await this.SaveState();
        }

        this._apps.forEach(app => {
            app.Kill();
        });
        const stuck = await Promise.all(this._apps.map(app =>
            Within("the end of an app that the driver ends", app.Ended, Limits.Load).then(() => null, InWords)));
        const problems = [...early, ...this.Problems(loggedErrors), ...stuck.filter(problem => problem !== null)];

        if (problems.length > 0) {
            await this.SaveState();
        }

        // Windows can hold a file of an ended web view for seconds. No other check uses the folder or waits for this.
        rm(this._folder, { recursive: true, force: true, maxRetries: 10, retryDelay: 50 }).catch((error: unknown) => {
            console.log(`The folder ${this._folder} stays: ${String(error)}`);
        });
        return problems;
    }

    /** The entries of the error logs of the users. */
    private LoggedEntries(): readonly string[] {
        return this._users.flatMap(user => user.LoggedErrors);
    }
}