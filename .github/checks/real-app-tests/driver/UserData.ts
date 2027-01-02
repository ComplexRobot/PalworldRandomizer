import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import Path from "node:path";
import { FieldsOf, type MessageFields } from "../../../../PalworldRandomizer.DomRenderer/Renderer/MessageFields.ts";
import { DiskName } from "../../../../PalworldRandomizer.DomRenderer/UI/GameFiles/GameFileNames.ts";
import type { GameFileName } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/GameFileName.js";

/** The path from the folder of the user to that with the data of all apps, on each system. */
const _dataPaths: ReadonlyMap<NodeJS.Platform, string> = new Map([["darwin", "Library/Application Support"],
    ["linux", ".local/share"], ["win32", "AppData/Local"]]);

/** The name of the folder with the data of the app. */
const _appFolder = "Palworld-Randomizer";

/** The name of the folder in it with the logs. */
const _logFolder = "Logs";

/** The start of each entry of the error log: a line with the time. */
const _entryStart = /^(?=\d{4}-\d\d-\d\d \d\d:\d\d:\d\dZ\r?$)/mu;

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

    /** Makes the folders of the user, that of the game under the given name. */
    public constructor(home: string, gameFolder: string) {
        this.Home = home;
        this.AllApps = Path.join(home, _dataPaths.get(process.platform) ?? "");
        this.AppFolder = Path.join(this.AllApps, _appFolder);
        this.GameFolder = Path.join(home, gameFolder);
        mkdirSync(this.AllApps, { recursive: true });
        mkdirSync(this.GameFolder);
        // The dialogs of Windows show a message when the user has no folder for the desktop.
        mkdirSync(Path.join(home, "Desktop"));
    }

    /** The paths of the two files of the game, by their names in the settings. */
    public get GamePaths(): Readonly<Record<GameFileName, string>> {
        return { Archive: Path.join(this.GameFolder, DiskName("Archive")),
            Mappings: Path.join(this.GameFolder, DiskName("Mappings")) };
    }

    /** The folder in which the app keeps its logs, if it wrote any. */
    public get LogFolder(): string {
        return Path.join(this.AppFolder, _logFolder);
    }

    /** What the error log holds. */
    public get ErrorLog(): string {
        return this.Read(Path.join(_logFolder, "errors.log"));
    }

    /** The entries of the error log. */
    public get LoggedErrors(): readonly string[] {
        return this.ErrorLog.split(_entryStart).filter(entry => entry !== "");
    }

    /** Puts a made-up file in the place of a file of the game. */
    public PutGameFile(name: GameFileName, madeUp: string): void {
        copyFileSync(madeUp, this.GamePaths[name]);
    }

    /** The text of the settings file of the name. */
    public RawSettings(name: string): string {
        return this.Read(Path.join("Config", name));
    }

    /** What the settings file of the name holds, nothing when it is missing. */
    public Settings(name: string): MessageFields {
        const settings: unknown = JSON.parse(this.RawSettings(name) || "{}");
        return FieldsOf(settings);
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