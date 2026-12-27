import { EndingOf, GameFileNames } from "../UI/GameFiles/GameFileNames.ts";
import type { GameFileName } from "../UI/Host/GameFileName.js";
import type { GameFileObstacle } from "../UI/Host/GameFileObstacle.js";
import type { IGameFile } from "../UI/Host/IGameFile.js";
import type { IGameFiles } from "../UI/Host/IGameFiles.js";
import { IsMac } from "../UI/Shared/System.ts";
import { TextOf, type Texts } from "../UI/Texts/Texts.ts";
import type { FileType } from "./FileType.js";
import { GamePath, PathOf } from "./GamePath.ts";
import type { ISystemFiles } from "./ISystemFiles.js";
import type { KeptPaths } from "./KeptPaths.ts";

/** The ending that stands for every file. */
const _anyEnding = "*";

/** A path in quotation marks, as Windows copies it with "Copy as path". */
const _quoted = /^"(.*)"$/;

/** The game files as paths on the computer. */
export class GameFiles implements IGameFiles {
    /** Whether the dialog itself has the switch to all files, which the one of macOS lacks. */
    public readonly HasAllFilesChoice = !IsMac();

    /** Null, because the dialog refuses no folder. */
    public readonly ChooseUnkept = null;

    /** Null, because no file needs a permission. */
    public readonly AskPermission = null;

    /** The files of the computer. */
    private readonly _files: ISystemFiles;

    /** The paths for the next start. */
    private readonly _kept: KeptPaths;

    /** Gives the texts of the app in the present language. */
    private readonly _texts: () => Texts;

    /** The path in the box of each file, or null for an empty box, as the UI last learned or told it. */
    private readonly _present = new Map<GameFileName, string | null>();

    /** Whether the dialog is open. */
    private _isChoosing = false;

    /** Takes the files of the computer, the kept paths and the texts of the dialog. */
    public constructor(files: ISystemFiles, kept: KeptPaths, texts: () => Texts) {
        this._files = files;
        this._kept = kept;
        this._texts = texts;
    }

    /** The file of the path, without the quotation marks around it. */
    public FileAt(path: string): IGameFile {
        return new GamePath(path.replace(_quoted, "$1"));
    }

    /** The file that was kept last, whether it is still there or not. */
    public async ReadKept(name: GameFileName): Promise<IGameFile | null> {
        const path = await this._kept.Read(name);

        // The user can have put another file into the box meanwhile.
        if (!this._present.has(name)) {
            this._present.set(name, path);
        }

        return path === null ? null : new GamePath(path);
    }

    /** Keeps the path of the file. Every path can be kept. */
    public async Keep(name: GameFileName, file: IGameFile | null): Promise<boolean> {
        const path = file === null ? null : PathOf(file);
        this._present.set(name, path);
        await this._kept.Keep(name, path);
        return true;
    }

    /** Has the host try the file, which can take as long as its drive needs to answer. */
    public Check(file: IGameFile): Promise<GameFileObstacle | null> {
        return this._files.FindFault(PathOf(file));
    }

    /**
     * Opens the dialog at the file in the box, or for an empty box at the other game file. Gives null at once while the
     * dialog is open already.
     */
    public async Choose(name: GameFileName, showsAllFiles: boolean): Promise<IGameFile | null> {
        if (this._isChoosing) {
            return null;
        }

        this._isChoosing = true;

        try {
            const present = [name, ...GameFileNames].map(file => this._present.get(file) ?? null);
            const nearest = present.find(path => path !== null) ?? null;
            const title = TextOf(this._texts(), `${name}DialogTitle`);
            const path = await this._files.Choose(title, this.TypesOf(name, showsAllFiles), nearest);
            return path === null ? null : new GamePath(path);
        } finally {
            this._isChoosing = false;
        }
    }

    /** The types for the dialog, none when it shows every file and cannot switch. */
    private TypesOf(name: GameFileName, showsAllFiles: boolean): readonly FileType[] {
        const texts = this._texts();
        const ownType: FileType = [TextOf(texts, `${name}TypeName`), EndingOf(name).slice(1)];

        if (this.HasAllFilesChoice) {
            return [ownType, [TextOf(texts, "AllFilesTypeName"), _anyEnding]];
        }

        return showsAllFiles ? [] : [ownType];
    }
}