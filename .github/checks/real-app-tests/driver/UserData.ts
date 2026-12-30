import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import Path from "node:path";
import type { IJsonReader } from "./IJsonReader.ts";

/** The names of the two files of the game, which the user chooses. */
export const GameFileNames = { Archive: "Pal-Windows.pak", Mappings: "Mappings.usmap" } as const;

/** The path from the folder of the user to that with the data of all apps, on each system. */
const _dataPaths: ReadonlyMap<NodeJS.Platform, string> = new Map([["darwin", "Library/Application Support"],
    ["linux", ".local/share"], ["win32", "AppData/Local"]]);

/** The name of the folder with the data of the app. */
const _appFolder = "Palworld-Randomizer";

/** The folders of a user who is new to the app, and what the app keeps there. */
export class UserData {
    /** The folder of the user. */
    public readonly Home: string;

    /** The folder with the data of all apps. */
    public readonly AllApps: string;

    /** The folder with the data of the app, which a new user does not have yet. */
    public readonly AppFolder: string;

    /** The folder with the two files of the game. */
    public readonly GameFolder: string;

    /** What of the error log the check read. */
    private _readLog = "";

    /** Makes the folders of the user. */
    public constructor(home: string) {
        this.Home = home;
        this.AllApps = Path.join(home, _dataPaths.get(process.platform) ?? "");
        this.AppFolder = Path.join(this.AllApps, _appFolder);
        this.GameFolder = Path.join(home, "Game");
        mkdirSync(this.AllApps, { recursive: true });
        mkdirSync(this.GameFolder);
        // The dialogs of Windows show a message when the user has no folder for the desktop.
        mkdirSync(Path.join(home, "Desktop"));
    }

    /** The paths of the two files of the game, by their names in the settings. */
    public get GamePaths(): Readonly<Record<keyof typeof GameFileNames, string>> {
        return { Archive: Path.join(this.GameFolder, GameFileNames.Archive),
            Mappings: Path.join(this.GameFolder, GameFileNames.Mappings) };
    }

    /** What the error log holds. The check that reads it answers for all of that. */
    public get ErrorLog(): string {
        this._readLog = this.WholeLog;
        return this._readLog;
    }

    /** What the error log holds, for the text of a failure. */
    public get WholeLog(): string {
        return this.Read("Logs/errors.log");
    }

    /** Gives what the app logged after the last read of the error log, which counts as read from then on. */
    public TakeUnreadLog(): string {
        const before = this._readLog;
        const log = this.ErrorLog;
        return log.startsWith(before) ? log.slice(before.length) : log;
    }

    /** Puts a made-up file in the place of a file of the game. */
    public PutGameFile(name: keyof typeof GameFileNames, madeUp: string): void {
        copyFileSync(madeUp, this.GamePaths[name]);
    }

    /** The text of the settings file of the name. */
    public RawSettings(name: string): string {
        return this.Read(Path.join("Config", name));
    }

    /** What the settings file of the name holds, nothing when it is missing. */
    public Settings(name: string): Readonly<Record<string, unknown>> {
        const reader: IJsonReader<Readonly<Record<string, unknown>>> = JSON;
        return reader.parse(this.RawSettings(name) || "{}");
    }

    /** Writes the file of the name as the settings from an earlier start. */
    public KeepSettings(name: string, settings: string | Readonly<Record<string, unknown>>): void {
        const file = Path.join(this.AppFolder, "Config", name);
        mkdirSync(Path.dirname(file), { recursive: true });
        writeFileSync(file, typeof settings === "string" ? settings : JSON.stringify(settings));
    }

    /** What the file in the folder of the app holds, empty when it is missing. */
    private Read(path: string): string {
        const file = Path.join(this.AppFolder, path);
        return existsSync(file) ? readFileSync(file, "utf8") : "";
    }
}