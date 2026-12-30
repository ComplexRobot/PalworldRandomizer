import type { GameFileName } from "../../../PalworldRandomizer.DomRenderer/UI/Host/GameFileName.js";
import type { GameFileObstacle } from "../../../PalworldRandomizer.DomRenderer/UI/Host/GameFileObstacle.js";
import type { IGameFile } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IGameFile.js";
import type { IGameFiles } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IGameFiles.js";
import type { ISettingsStorage } from "../../../PalworldRandomizer.DomRenderer/UI/Host/ISettingsStorage.js";
import type { MadeUpDialogs } from "./MadeUpDialogs.ts";
import type { MadeUpDisk } from "./MadeUpDisk.ts";
import { MadeUpFile, OwnFile } from "./MadeUpFile.ts";

/** A path in quotation marks, as Windows copies it with "Copy as path". */
const _quoted = /^"(.*)"$/;

/** The number of spaces before each setting in the saved text. */
const _indentation = 4;

/** What the text of the settings holds, or nothing for a text that is no JSON object. */
function SettingsIn(text: string | null): Readonly<Record<string, unknown>> {
    try {
        const saved: unknown = JSON.parse(text ?? "{}");
        return typeof saved === "object" ? { ...saved } : {};
    } catch (error: unknown) {
        if (error instanceof SyntaxError) {
            return {};
        }

        throw error;
    }
}

/** The choice of the game files in the made-up desktop app, where each file is its path. */
export class DesktopGameFiles implements IGameFiles {
    /** Whether the dialog itself has the switch to all files, which the one of macOS lacks. */
    public readonly HasAllFilesChoice: boolean;

    /** Null, because the dialog refuses no folder. */
    public readonly ChooseUnkept = null;

    /** Null, because no file needs a permission. */
    public readonly AskPermission = null;

    /** The disk with the files. */
    private readonly _disk: MadeUpDisk;

    /** The dialogs. */
    private readonly _dialogs: MadeUpDialogs;

    /** The settings of the app, among which it keeps the paths. */
    private readonly _settings: ISettingsStorage;

    /** Takes whether the app runs on a Mac, the disk, the dialogs and the settings of the app. */
    public constructor(isMac: boolean, disk: MadeUpDisk, dialogs: MadeUpDialogs, settings: ISettingsStorage) {
        this.HasAllFilesChoice = !isMac;
        this._disk = disk;
        this._dialogs = dialogs;
        this._settings = settings;
    }

    /** The file of the path, without the quotation marks around it. */
    public FileAt(path: string): MadeUpFile {
        const plain = path.replace(_quoted, "$1");
        return new MadeUpFile(plain, plain, true);
    }

    /** The file whose path the settings hold, whether it is still there or not. */
    public async ReadKept(name: GameFileName): Promise<IGameFile | null> {
        const path = SettingsIn(await this._settings.Read())[name];
        return typeof path === "string" ? this.FileAt(path) : null;
    }

    /** Keeps the path of the file in the settings. */
    public async Keep(name: GameFileName, file: IGameFile | null): Promise<boolean> {
        const path = file === null ? undefined : OwnFile(file).Path;
        await this._settings.Change(text =>
            JSON.stringify({ ...SettingsIn(text), [name]: path }, null, _indentation));
        return true;
    }

    /** Looks at the path on the disk. Rejects for a file that the system refuses. */
    public async Check(file: IGameFile): Promise<GameFileObstacle | null> {
        const { Path: path } = OwnFile(file);
        await Promise.resolve();
        const item = this._disk.ItemAt(path);

        if (item?.Kind === "Locked") {
            throw new Error(`The system refuses the file ${path} (made up).`);
        }

        return item === null ? "Missing" : item.Kind === "Folder" ? "Folder" : null;
    }

    /** Opens the dialog. */
    public Choose(name: GameFileName, showsAllFiles: boolean): Promise<IGameFile | null> {
        const asked = `Choose ${name}${showsAllFiles ? " among all files" : ""}`;
        return this._dialogs.Open(asked, path => this.FileAt(path));
    }
}