import { EndingOf } from "../UI/GameFiles/GameFileNames.ts";
import type { GameFileName } from "../UI/Host/GameFileName.js";
import type { GameFileObstacle } from "../UI/Host/GameFileObstacle.js";
import type { IFileFailure } from "../UI/Host/IFileFailure.js";
import type { IGameFile } from "../UI/Host/IGameFile.js";
import type { IGameFiles } from "../UI/Host/IGameFiles.js";
import { IsMac } from "../UI/Shared/System.ts";
import { TextOf, type Texts } from "../UI/Texts/Texts.ts";
import { BrowserFile } from "./BrowserFile.ts";
import { ChooseFile, PickFile } from "./FileDialogs.ts";
import { WatchFileDrags } from "./FileDrags.ts";
import type { FilePicker } from "./FilePicker.js";
import type { KeptHandles } from "./KeptHandles.ts";

/** Whether the page runs on an iPhone or an iPad, whose browser can name itself after a Mac, which has no touch. */
function IsPhoneOrPad(): boolean {
    return IsMac() && navigator.maxTouchPoints > 0;
}

/** The file as this host made it. Throws for one that another host made. */
export function OwnFile(file: IGameFile): BrowserFile {
    if (!(file instanceof BrowserFile)) {
        throw new Error(`The browser version did not make the file ${file.Text}.`);
    }

    return file;
}

/**
 * Lets the user choose a file for the name in the ordinary dialog of the browser. On an iPhone and an iPad, that dialog
 * can refuse every file when it shall show those of an ending that the system does not know, so it then shows all.
 */
async function ChooseOrdinary(name: GameFileName): Promise<BrowserFile | null> {
    const file = await ChooseFile(document, IsPhoneOrPad() ? null : EndingOf(name));
    return file && new BrowserFile(file.name, file);
}

/**
 * The choice of the game files in the browser version. Chromium remembers a file by its handle and asks the user for
 * the permission on the next visit. In Firefox and Safari the user chooses both files on every visit.
 */
export class BrowserGameFiles implements IGameFiles {
    /** The dialogs of the browser have a choice of all files, or no way to show them. */
    public readonly HasAllFilesChoice = true;

    /** A page gets no file by its path. */
    public readonly FileAt = null;

    /** Opens the ordinary dialog, for a file in a folder that the first dialog refuses, such as Program Files. */
    public readonly ChooseUnkept: IGameFiles["ChooseUnkept"];

    /** Has the browser ask for the permission to read the files that it remembered. */
    public readonly AskPermission: IGameFiles["AskPermission"];

    /** The dialog whose files the browser can remember, or null where it has none. */
    private readonly _pick: FilePicker | null;

    /** The handles of the files that the browser remembers. */
    private readonly _kept: Pick<KeptHandles, "Read" | "Save">;

    /** Gives the texts of the app in the present language. */
    private readonly _texts: () => Texts;

    /** Takes what the browser offers in the window of the page, the kept handles and what gives the texts. */
    public constructor(page: Pick<Window, "showOpenFilePicker">, kept: Pick<KeptHandles, "Read" | "Save">,
        texts: () => Texts) {
        this._pick = page.showOpenFilePicker ?? null;
        this._kept = kept;
        this._texts = texts;
        this.ChooseUnkept = this._pick && ChooseOrdinary;
        this.AskPermission = this._pick && (async files => {
            await Promise.all(files.map(file => OwnFile(file).AskPermission()));
        });
    }

    /** The file that the browser remembers for the name, or null. */
    public async ReadKept(name: GameFileName): Promise<IGameFile | null> {
        const handle = await this._kept.Read(name);
        return handle && new BrowserFile(handle.name, handle);
    }

    /**
     * Has the browser remember the file for the name, or forget the one before. Gives whether the next visit can read
     * it. Chromium reads a file that the user dropped from a folder like Program Files on this visit alone, and refuses
     * the handle that comes back from the database. So this reads the file by that handle, and forgets one it cannot.
     */
    public async Keep(name: GameFileName, file: IGameFile | null): Promise<boolean> {
        await this._kept.Save(name, file && OwnFile(file).Handle);
        const kept = await this.ReadKept(name);

        if (kept === null || await this.Check(kept) === null) {
            return kept !== null;
        }

        await this._kept.Save(name, null);
        return false;
    }

    /** Why the page cannot read the file at this moment, or null when it can. */
    public Check(file: IGameFile): Promise<GameFileObstacle | IFileFailure | null> {
        return OwnFile(file).Check();
    }

    /** Lets the user choose a file for the name in the dialog whose files the browser can remember, if it has one. */
    public async Choose(name: GameFileName): Promise<IGameFile | null> {
        if (this._pick === null) {
            return ChooseOrdinary(name);
        }

        const handle = await PickFile(this._pick, name, TextOf(this._texts(), `${name}TypeName`));
        return handle && new BrowserFile(handle.name, handle);
    }

    /** Hands each step of a drag with files to changed. */
    public WatchDrags(changed: Parameters<IGameFiles["WatchDrags"]>[0]): void {
        WatchFileDrags(document, changed);
    }
}