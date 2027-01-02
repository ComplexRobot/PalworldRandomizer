import type { GameFileName } from "../../../PalworldRandomizer.DomRenderer/UI/Host/GameFileName.js";
import type { GameFileObstacle } from "../../../PalworldRandomizer.DomRenderer/UI/Host/GameFileObstacle.js";
import type { IFileFailure } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IFileFailure.js";
import type { IGameFile } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IGameFile.js";
import type { IGameFiles } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IGameFiles.js";
import type { IMadeUpStart } from "./IMadeUpStart.ts";
import type { MadeUpDialogs } from "./MadeUpDialogs.ts";
import type { MadeUpDisk } from "./MadeUpDisk.ts";
import { MadeUpFile, OwnFile } from "./MadeUpFile.ts";
import { IsReadable } from "./MadeUpItem.ts";
import type { MadeUpSystem } from "./MadeUpSystem.ts";
import { NameAtEnd } from "./NameAtEnd.ts";

/** The file at the path as a page knows it: its name alone. */
function NamedFile(path: string, canBeKept: boolean): MadeUpFile {
    return new MadeUpFile(NameAtEnd(path), path, canBeKept);
}

/** The choice of the game files in the made-up browser version. Chromium alone can remember a file. */
export class BrowserGameFiles implements IGameFiles {
    /** The dialogs of the browser have a choice of all files, or no way to show them. */
    public readonly HasAllFilesChoice = true;

    /** Null, because a page gets no file by its path. */
    public readonly FileAt = null;

    /** Opens the dialog for a file that the browser does not remember, in Chromium alone. */
    public readonly ChooseUnkept: IGameFiles["ChooseUnkept"];

    /** Has the user give the permission to read the files, in Chromium alone. */
    public readonly AskPermission: IGameFiles["AskPermission"];

    /** The browser. */
    private readonly _system: MadeUpSystem;

    /** Whether the browser remembers files. */
    private readonly _canKeep: boolean;

    /** The disk with the files. */
    private readonly _disk: MadeUpDisk;

    /** The dialogs. */
    private readonly _dialogs: MadeUpDialogs;

    /** The path of each file that the browser remembers. */
    private readonly _kept: Map<string, string>;

    /** The paths of the files of an earlier visit that the user has not let the page read on this one. */
    private readonly _forbidden: Set<string>;

    /** Whether the user clicked just now. */
    private readonly _isClicked: () => boolean;

    /** Takes the disk, the dialogs and what the app finds at its start: the browser and what that remembers. */
    public constructor(disk: MadeUpDisk, dialogs: MadeUpDialogs, start: IMadeUpStart) {
        const { System: system, KeptFiles: kept = {}, IsPermitted: isPermitted = false } = start;
        const canKeep = system === "Chromium";
        this._system = system;
        this._canKeep = canKeep;
        this._disk = disk;
        this._dialogs = dialogs;
        this._kept = new Map(Object.entries(kept));
        this._forbidden = new Set(isPermitted ? [] : this._kept.values());
        this._isClicked = start.IsClicked ?? (() => navigator.userActivation.isActive);
        this.ChooseUnkept = canKeep
            ? name => this._dialogs.Open(`ChooseUnkept ${name}`, path => this.PickedFile(path, false)) : null;
        this.AskPermission = canKeep ? files => this.Permit(files) : null;
    }

    /** The file at the path as a drop gives it to the page: without a handle when that cannot read the file. */
    public DroppedFile(path: string): MadeUpFile {
        return this.PickedFile(path, this._canKeep && IsReadable(this._disk.ItemAt(path)));
    }

    /** Whether the page can open the file. The browser gives the page one without a handle in any case. */
    public CanOpen(file: MadeUpFile): boolean {
        const item = this._disk.ItemAt(file.Path);
        return item?.Kind !== "Folder"
            && (!file.CanBeKept || (IsReadable(item) && !this._forbidden.has(file.Path)));
    }

    /** The file that the browser remembers for the name, or null. */
    public async ReadKept(name: GameFileName): Promise<IGameFile | null> {
        await Promise.resolve();
        const path = this._kept.get(name);
        return path === undefined ? null : NamedFile(path, true);
    }

    /** Has the browser remember the file, if it can read it later. Gives whether it does. */
    public async Keep(name: GameFileName, file: IGameFile | null): Promise<boolean> {
        const own = file === null ? null : OwnFile(file);
        await Promise.resolve();
        this._kept.delete(name);

        if (own === null || !own.CanBeKept || this.ObstacleOf(own) !== null) {
            return false;
        }

        this._kept.set(name, own.Path);
        return true;
    }

    /** Why the page cannot read the file, or null when it can. */
    public async Check(file: IGameFile): Promise<GameFileObstacle | IFileFailure | null> {
        const own = OwnFile(file);
        await Promise.resolve();
        const obstacle = this.ObstacleOf(own);

        if (obstacle === null) {
            own.Look(this._disk.ItemAt(own.Path));
        }

        return obstacle;
    }

    /**
     * Opens the dialog whose files the browser remembers, or gives null at once while it is open already. Firefox and
     * Safari have the ordinary dialog alone, and open it once more.
     */
    public Choose(name: GameFileName): Promise<IGameFile | null> {
        return this._dialogs[this._canKeep ? "OpenOnce" : "Open"](`Choose ${name}`, path => this.PickedFile(path));
    }

    /** The file at the path as the page gets it from a dialog, which lets the page read it on this visit. */
    private PickedFile(path: string, canBeKept = this._canKeep): MadeUpFile {
        if (canBeKept) {
            this._forbidden.delete(path);
        }

        return NamedFile(path, canBeKept);
    }

    /** Why the page cannot read the file, or null when it can. */
    private ObstacleOf(file: MadeUpFile): GameFileObstacle | IFileFailure | null {
        const item = this._disk.ItemAt(file.Path);
        const hasChanged = !file.CanBeKept && file.HasChanged(item);

        if (item?.Kind === "Folder") {
            return "Folder";
        }

        if (this._forbidden.has(file.Path) && file.CanBeKept) {
            return "NeedsPermission";
        }

        if (item === null && this._system !== "Firefox") {
            return hasChanged ? "Changed" : "Missing";
        }

        if (item === null || item.Kind === "Locked") {
            return {
                Obstacle: hasChanged ? "Changed" : "Unopened",
                Error: new Error(`The app cannot read ${file.Text} (made up).`),
            };
        }

        return hasChanged ? "Changed" : null;
    }

    /**
     * Has the browser ask the user for the permission to read those of the files that need it, which the user gives.
     * Rejects without a click, because the browser then does not ask. No question gets this permission. The test "One
     * click allows the app to read both remembered files on a later visit and loads the game" in
     * browser-version-tests/tests/FileTests.ts gives it to the app, with a made-up answer of the browser.
     */
    private async Permit(files: readonly IGameFile[]): Promise<void> {
        const asked = files.map(OwnFile).filter(file => file.CanBeKept && this._forbidden.has(file.Path));
        const isClicked = this._isClicked();
        await Promise.resolve();

        if (asked.length === 0) {
            return;
        }

        if (!isClicked) {
            throw new DOMException("The browser asks for a permission only after a click (made up).", "SecurityError");
        }

        asked.forEach(file => {
            this._forbidden.delete(file.Path);
        });
    }
}