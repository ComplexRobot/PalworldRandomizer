import { existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import Path from "node:path";
import { DotNetVersion } from "../../../PalworldRandomizer.DomRenderer/Tauri/DotNetVersion.ts";
import type { FileAccess } from "../made-up-host/FileAccess.ts";
import { DesktopSystem } from "./DesktopSystem.ts";
import { ErrorEntries } from "./ErrorEntries.ts";
import { WorkFolder } from "./Paths.ts";
import { RemoveFolder } from "./RemoveFolder.ts";
import type { Situation } from "./Situation.ts";
import { SmallDisk } from "./SmallDisk.ts";
import { Allow, FileMode, FolderMode, Refuse, RefuseReading } from "./SystemRights.ts";

/** The mode of a folder in which nothing can be made or removed. */
const _fixedFolderMode = 0o500;

/** The rights to make files and folders in a folder of Windows. */
const _makingRights = "WD,AD";

/** The folder above the data folder of the app. On Linux it is one of the questions, which a variable names. */
function FindDataHome(): string {
    if (process.platform !== "win32") {
        return process.platform === "darwin" ? Path.join(homedir(), "Library/Application Support")
            : Path.join(WorkFolder, "data");
    }

    const { LOCALAPPDATA: home } = process.env;

    if (home === undefined) {
        throw new Error("The variable LOCALAPPDATA does not name the folder above the data folder of the app.");
    }

    return home;
}

/** The folder above the data folder of the app. */
export const DataHome = FindDataHome();

/** The data folder of the desktop app, which later tests on this computer use too. */
export class AppData {
    /** The folder. */
    private readonly _folder = Path.join(DataHome, "Palworld-Randomizer");

    /** The folder with the settings files. */
    private readonly _settings = this.At("Config");

    /** The folder of the icons. */
    private readonly _icons = this.At("Images");

    /** The icon that a deed refuses. */
    private readonly _lockedIcon = Path.join(this._icons, "PalIcon/T_MadeUpPal.png");

    /** The folder of the .NET that the app installs. The situation FileForDotNet has a file in its place. */
    private readonly _installedDotNet = this.At(`DotNet/${DotNetVersion}`);

    /** The folder with the numbered folders of the web views. */
    private readonly _webViews = this.At("WebView");

    /** A file that the app removes from the first one. The situation HeldWebView has a folder in its place. */
    private readonly _heldFile = Path.join(this._webViews, "1/EBWebView/lockfile");

    /** The same file in the second one, which its web view has as long as it runs. */
    private readonly _nextFile = Path.join(this._webViews, "2/EBWebView/lockfile");

    /** The small disk with the settings files, on Linux alone. */
    private readonly _disk: SmallDisk | null;

    /** Makes the folder of the settings, on Linux with a small disk in its place. */
    public constructor() {
        mkdirSync(this._settings, { recursive: true, mode: FolderMode });
        this._disk = DesktopSystem() === "Linux" ? new SmallDisk(this._settings) : null;
    }

    /** The path in the data folder. */
    public At(name: string): string {
        return Path.join(this._folder, name);
    }

    /** The entries of the error log. */
    public ReadLog(): readonly string[] {
        const log = this.At("Logs/errors.log");
        return existsSync(log) ? ErrorEntries(readFileSync(log, "utf8")) : [];
    }

    /**
     * Removes the settings, the log, the icons and each fault, also those that a crashed driver left. The folder of the
     * settings stays, because the small disk can lie in it.
     */
    public Clear(): void {
        if (existsSync(this._lockedIcon)) {
            Allow(this._lockedIcon, FileMode);
        }

        this.FreeSettings();
        [this._icons, this.At("Logs"), ...readdirSync(this._settings).map(name => Path.join(this._settings, name))]
            .forEach(RemoveFolder);
        this.RemoveFaults();
    }

    /** Saves the text in the settings file of the name. */
    public SaveSettings(name: string, text: string): void {
        writeFileSync(Path.join(this._settings, name), text);
    }

    /** Puts a file in the place of a folder, or a folder in the place of a file, where the situation has that. */
    public PlantFault(situation: Situation): void {
        if (situation === "FileForDotNet") {
            RemoveFolder(this._installedDotNet);
            mkdirSync(Path.dirname(this._installedDotNet), { recursive: true });
            writeFileSync(this._installedDotNet, "");
        } else if (situation === "HeldWebView") {
            // Waits for the browser of the app before, which runs on for a moment. The app takes no folder in use.
            RemoveFolder(this._webViews);
            mkdirSync(this._heldFile, { recursive: true });
        }
    }

    /** Removes what PlantFault put into its place, and nothing that the app put there. */
    public RemoveFaults(): void {
        if (statSync(this._installedDotNet, { throwIfNoEntry: false })?.isFile() === true) {
            RemoveFolder(this._installedDotNet);
        }

        if (statSync(this._heldFile, { throwIfNoEntry: false })?.isDirectory() === true) {
            RemoveFolder(this._heldFile);
        }
    }

    /** Fails when the app did not take the folder after the held one. Only WebView2 is sure to write there. */
    public RequireNextWebView(): void {
        if (process.platform === "win32" && !existsSync(this._nextFile)) {
            throw new Error(`The app has no web view in the folder after the held one: ${this._nextFile} is missing.`);
        }
    }

    /** Lets the app read and save the settings file, or refuses what the access says. */
    public SetAccess(name: string, access: FileAccess): void {
        this.FreeSettings();

        if (access === "Locked") {
            RefuseReading(Path.join(this._settings, name));
        } else if (access === "ReadOnly") {
            Refuse(this._settings, _makingRights, _fixedFolderMode);
        } else if (access === "FullDisk") {
            this._disk?.Fill();
        }
    }

    /** Has the system refuse the icon of the Pal. */
    public LockIcon(): void {
        RefuseReading(this._lockedIcon);
    }

    /** Leaves nothing of the questions in the folder. */
    public End(): void {
        this.Clear();
        this._disk?.Unmount();
    }

    /** Lets the app read and save every settings file. */
    private FreeSettings(): void {
        Allow(this._settings, FolderMode);
        this._disk?.Clear();
        readdirSync(this._settings).forEach(name => {
            Allow(Path.join(this._settings, name), FileMode);
        });
    }
}