import type { GameFileName } from "../../../PalworldRandomizer.DomRenderer/UI/Host/GameFileName.js";
import type { GameFileObstacle } from "../../../PalworldRandomizer.DomRenderer/UI/Host/GameFileObstacle.js";
import type { IFileFailure } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IFileFailure.js";
import type { IGameFile } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IGameFile.js";
import type { IGameFiles } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IGameFiles.js";
import type { KeptFiles } from "./KeptFiles.ts";
import type { MadeUpDialogs } from "./MadeUpDialogs.ts";
import type { MadeUpDisk } from "./MadeUpDisk.ts";
import { MadeUpFile, OwnFile } from "./MadeUpFile.ts";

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

    /** Takes whether the browser is Chromium, the disk, the dialogs and what the browser remembers. */
    public constructor(canKeep: boolean, disk: MadeUpDisk, dialogs: MadeUpDialogs, kept: KeptFiles) {
        this._canKeep = canKeep;
        this._disk = disk;
        this._dialogs = dialogs;
        this._kept = new Map(Object.entries(kept));
        this._forbidden = new Set(this._kept.values());
        this.ChooseUnkept = canKeep
            ? name => this._dialogs.Open(`ChooseUnkept ${name}`, path => this.PickedFile(path, false)) : null;
        this.AskPermission = canKeep ? files => this.Permit(files) : null;
    }

    /** The file at the path as the page gets it from a dialog or a drop: its name alone. */
    public PickedFile(path: string, canBeKept = this._canKeep): MadeUpFile {
        return new MadeUpFile(path.replace(/^.*[\\/]/, ""), path, canBeKept);
    }

    /** Whether the page can open the file. The browser gives the page one without a handle in any case. */
    public CanOpen(file: MadeUpFile): boolean {
        const kind = this._disk.ItemAt(file.Path)?.Kind;
        return kind !== "Folder"
            && (!file.CanBeKept || (kind !== undefined && kind !== "Locked" && !this._forbidden.has(file.Path)));
    }

    /** The file that the browser remembers for the name, or null. */
    public async ReadKept(name: GameFileName): Promise<IGameFile | null> {
        await Promise.resolve();
        const path = this._kept.get(name);
        return path === undefined ? null : this.PickedFile(path);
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
            own.FirstLook ??= this._disk.ItemAt(own.Path);
        }

        return obstacle;
    }

    /** Opens the dialog whose files the browser remembers, or the ordinary one where it has none. */
    public Choose(name: GameFileName): Promise<IGameFile | null> {
        return this._dialogs.Open(`Choose ${name}`, path => this.PickedFile(path));
    }

    /** Why the page cannot read the file, or null when it can. */
    private ObstacleOf(file: MadeUpFile): GameFileObstacle | IFileFailure | null {
        const item = this._disk.ItemAt(file.Path);
        const hasChanged = !file.CanBeKept && file.FirstLook !== null && file.FirstLook !== item;

        if (item?.Kind === "Folder") {
            return "Folder";
        }

        if (this._forbidden.has(file.Path) && file.CanBeKept) {
            return "NeedsPermission";
        }

        if (item === null) {
            return hasChanged ? "Changed" : "Missing";
        }

        if (item.Kind === "Locked") {
            return {
                Obstacle: hasChanged ? "Changed" : "Unopened",
                Error: new Error(`The app cannot read ${file.Text} (made up).`),
            };
        }

        return hasChanged ? "Changed" : null;
    }

    /** Has the user give the page the permission to read the files. */
    private async Permit(files: readonly IGameFile[]): Promise<void> {
        await Promise.resolve();
        files.forEach(file => {
            this._forbidden.delete(OwnFile(file).Path);
        });
    }
}