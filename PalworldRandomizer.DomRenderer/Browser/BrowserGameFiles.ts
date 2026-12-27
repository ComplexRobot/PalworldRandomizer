import { EndingOf } from "../UI/GameFiles/GameFileNames.ts";
import type { GameFileName } from "../UI/Host/GameFileName.js";
import type { GameFileObstacle } from "../UI/Host/GameFileObstacle.js";
import type { IFileFailure } from "../UI/Host/IFileFailure.js";
import type { IGameFile } from "../UI/Host/IGameFile.js";
import type { IGameFiles } from "../UI/Host/IGameFiles.js";
import { IsMac } from "../UI/Shared/System.ts";
import { TextOf, type Texts } from "../UI/Texts/Texts.ts";
import { BrowserFile } from "./BrowserFile.ts";
import { WatchDialog } from "./DialogWatch.ts";
import { ChooseFile, IsRefusal, PickFile } from "./FileDialogs.ts";
import { WatchFileDrags } from "./FileDrags.ts";
import type { FilePicker } from "./FilePicker.js";
import type { KeptHandles } from "./KeptHandles.ts";

/** The parts of the window of the page that the choice of the files needs, with what the browser offers in it. */
type FilePage = Parameters<typeof WatchDialog>[0] & Pick<Window, "showOpenFilePicker">;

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
async function ChooseOrdinary(page: Document, name: GameFileName): Promise<BrowserFile | null> {
    const file = await ChooseFile(page, IsPhoneOrPad() ? null : EndingOf(name));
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

    /** The window of the page. */
    private readonly _page: FilePage;

    /** The dialog whose files the browser can remember, or null where it has none. */
    private readonly _pick: FilePicker | null;

    /** The handles of the files that the browser remembers. */
    private readonly _kept: Pick<KeptHandles, "Read" | "Save">;

    /** Gives the texts of the app in the present language. */
    private readonly _texts: () => Texts;

    /** Whether the dialog whose files the browser can remember is open. */
    private _isPicking = false;

    /** Learns after each dialog whether the window was too small for it, or null while nothing watches that. */
    private _takeRefusal: ((isRefused: boolean) => void) | null = null;

    /** Takes the window of the page, the kept handles and what gives the texts. */
    public constructor(page: FilePage, kept: Pick<KeptHandles, "Read" | "Save">, texts: () => Texts) {
        this._page = page;
        this._pick = page.showOpenFilePicker ?? null;
        this._kept = kept;
        this._texts = texts;
        this.ChooseUnkept = this._pick && (name => this.Watch(() => ChooseOrdinary(page.document, name)));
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

    /**
     * Lets the user choose a file for the name in the dialog whose files the browser can remember, if it has one. Gives
     * null at once while that dialog is open already.
     */
    public async Choose(name: GameFileName): Promise<IGameFile | null> {
        const pick = this._pick;

        if (pick === null) {
            return ChooseOrdinary(this._page.document, name);
        }

        return this._isPicking ? null : this.Watch(() => this.Pick(pick, name));
    }

    /**
     * Tells changed after each dialog from now on whether Chromium refused it because its window is too small. No other
     * browser refuses one.
     */
    public WatchRefusals(changed: (isRefused: boolean) => void): void {
        this._takeRefusal = changed;
    }

    /** Hands each step of a drag with files to changed. */
    public WatchDrags(changed: Parameters<IGameFiles["WatchDrags"]>[0]): void {
        WatchFileDrags(document, changed);
    }

    /** Lets the user choose a file and tells whether the window was too small for the dialog. */
    private async Watch(choose: () => Promise<BrowserFile | null>): Promise<BrowserFile | null> {
        const endWatch = WatchDialog(this._page);

        try {
            return await choose();
        } finally {
            this._takeRefusal?.(endWatch());
        }
    }

    /**
     * Opens the dialog whose files the browser can remember, or the ordinary one when the browser does not let the page
     * open that one. The refusal leaves the page the right to open a dialog that the click gave it.
     */
    private async Pick(pick: FilePicker, name: GameFileName): Promise<BrowserFile | null> {
        try {
            const handle = await this.PickHandle(pick, name);
            return handle && new BrowserFile(handle.name, handle);
        } catch (error: unknown) {
            if (IsRefusal(error)) {
                return ChooseOrdinary(this._page.document, name);
            }

            throw error;
        }
    }

    /** Opens the dialog whose files the browser can remember, and notes that it is open. */
    private async PickHandle(pick: FilePicker, name: GameFileName): Promise<FileSystemFileHandle | null> {
        this._isPicking = true;

        try {
            return await PickFile(pick, name, TextOf(this._texts(), `${name}TypeName`));
        } finally {
            this._isPicking = false;
        }
    }
}