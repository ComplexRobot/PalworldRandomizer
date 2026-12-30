import { mkdirSync, mkdtempSync, realpathSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import Path from "node:path";
import { App } from "./App.ts";
import type { IDragSource } from "./IDragSource.ts";
import type { IMachine } from "./IMachine.ts";
import type { ISharedApp } from "./ISharedApp.ts";
import type { RunningApp } from "./RunningApp.ts";
import { UserData } from "./UserData.ts";
import { WaitForUse } from "./WaitForUse.ts";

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

    /** The number of users so far. */
    private _users = 0;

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

    /** How often the check started the app. */
    public get StartCount(): number {
        return this._apps.length;
    }

    /** What the apps of the check told and got last, for the text of a failure. */
    public get History(): string {
        return this._apps.map(app => app.History).join("\n\n");
    }

    /** The path of the made-up file of the name. */
    public MadeUpFile(name: string): string {
        return Path.join(this._madeUpFiles, name);
    }

    /** A new user, whose folder with the files of the game holds a valid archive and a valid mapping file. */
    public NewUser(): UserData {
        const home = Path.join(this._folder, `User ${String(++this._users)}`);
        mkdirSync(home);
        const user = new UserData(home);
        user.PutGameFile("Archive", this.MadeUpFile("archive.pak"));
        user.PutGameFile("Mappings", this.MadeUpFile("mappings.usmap"));
        return user;
    }

    /** A user who chose both files of the game at an earlier start, and nothing else. */
    public NewUserWithFiles(): UserData {
        const user = this.NewUser();
        user.KeepSettings("Setup.json", user.GamePaths);
        return user;
    }

    /** Starts the app for the user, and returns before its page shows. */
    public async Launch(user: UserData, variables: Readonly<Record<string, string>> = {}): Promise<RunningApp> {
        await this._shared?.Close();
        const start = { User: user, Variables: variables };
        const app = await (this._isApart ? this._machine.StartApart(start) : this._machine.Start(start));
        this._apps.push(app);
        return app;
    }

    /** Starts the app for the user, and returns once the user can use it. */
    public async Start(user: UserData, variables: Readonly<Record<string, string>> = {}): Promise<App> {
        const running = await this.Launch(user, variables);
        await running.Phase("UIShown");
        const app = new App(running);

        if (!this._isApart) {
            await WaitForUse(app);
        }

        return app;
    }

    /**
     * An app with a page that no check used yet, whose user chose both files of the game before. Other checks can have
     * changed the settings of that user.
     */
    public NewPage(): Promise<App> {
        if (this._shared === null) {
            throw new Error("Nothing shares an app here. Start one.");
        }

        return this._shared.NewPage();
    }

    /** Ends each app of the check and removes its folder. */
    public async Close(): Promise<void> {
        this._apps.forEach(app => {
            app.Kill();
        });
        await Promise.all(this._apps.map(app => app.Ended));

        try {
            rmSync(this._folder, { recursive: true, force: true, maxRetries: 10, retryDelay: 50 });
        } catch (error: unknown) {
            // Windows can hold a file of an ended web view for longer. No other check uses the folder.
            console.log(`The folder ${this._folder} stays: ${String(error)}`);
        }
    }
}