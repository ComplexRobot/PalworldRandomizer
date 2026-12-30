import { mkdirSync, mkdtempSync, realpathSync, writeFileSync } from "node:fs";
import { rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import Path from "node:path";
import { SettingsName } from "../../../../PalworldRandomizer.DomRenderer/UI/Settings/SettingsName.ts";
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
import { Within } from "./Waits.ts";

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

    /** The users. */
    private readonly _users: UserData[] = [];

    /** What of the apps Problems looked at. */
    private readonly _seen = new Set<string>();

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

    /** How often the check started the app. */
    public get StartCount(): number {
        return this._apps.length;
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
        { IsHidden: isHidden = false, MustOpenInFront: mustOpenInFront = false }: Partial<Pick<IAppStart,
            "IsHidden" | "MustOpenInFront">> = {}): Promise<RunningApp> {
        await this._shared?.Close();
        const start = { User: user, Variables: variables, IsHidden: isHidden, MustOpenInFront: mustOpenInFront };
        const app = await (this._isApart ? this._machine.StartApart(start) : this._machine.Start(start));
        this._apps.push(app);
        return app;
    }

    /** Starts the app for the user, and returns once the user can use it. */
    public async Start(user: UserData, variables: Readonly<Record<string, string>> = {}): Promise<App> {
        return this.Use(await this.Launch(user, variables));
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

    /**
     * What went wrong in the apps since the last call: each entry of an error log that holds none of the texts, and
     * each app that ended by itself.
     */
    public Problems(loggedErrors: readonly string[] = []): readonly string[] {
        const entries = this._users.flatMap(user => user.LoggedErrors);
        const ends = this._apps.map(app => app.EndProblem).filter(problem => problem !== null);
        const [newEntries = [], newEnds = []] = [entries, ends].map(texts =>
            texts.filter(text => !this._seen.has(text)));
        [...newEntries, ...newEnds].forEach(text => this._seen.add(text));
        return [...newEntries.filter(entry => !loggedErrors.some(text => entry.includes(text))).map(entry =>
            `the app wrote into its error log: ${entry}`), ...newEnds];
    }

    /**
     * Ends each app of the check, gives what Problems gives then with each app that nobody could end, and has the
     * folder of the check removed.
     */
    public async Close(loggedErrors: readonly string[] = []): Promise<readonly string[]> {
        this._apps.forEach(app => {
            app.Kill();
        });
        const stuck = await Promise.all(this._apps.map(app =>
            Within(Limits.Load, "the end of an app that the driver ends", app.Ended).then(() => null, InWords)));
        const problems = [...this.Problems(loggedErrors), ...stuck.filter(problem => problem !== null)];

        // Windows can hold a file of an ended web view for seconds. No other check uses the folder or waits for this.
        rm(this._folder, { recursive: true, force: true, maxRetries: 10, retryDelay: 50 }).catch((error: unknown) => {
            console.log(`The folder ${this._folder} stays: ${String(error)}`);
        });
        return problems;
    }
}