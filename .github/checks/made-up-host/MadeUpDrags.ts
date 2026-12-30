import type { DragListener } from "../../../PalworldRandomizer.DomRenderer/UI/Host/DragListener.js";
import type { FileDrag } from "../../../PalworldRandomizer.DomRenderer/UI/Host/FileDrag.js";
import type { IFileDrags } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IFileDrags.js";
import type { IGameFile } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IGameFile.js";
import type { IPoint } from "../../../PalworldRandomizer.DomRenderer/UI/Shared/IPoint.ts";

/** The files that a test drags over the page as the user does. */
export class MadeUpDrags implements IFileDrags {
    /** The listeners of the UI. */
    private readonly _listeners: DragListener[] = [];

    /** Makes the file of a path for the UI. */
    private readonly _fileAt: (path: string) => IGameFile;

    /** Takes what makes the file of a path. */
    public constructor(fileAt: (path: string) => IGameFile) {
        this._fileAt = fileAt;
    }

    /** Hands the listener each step of a drag from now on. */
    public Watch(changed: DragListener): void {
        this._listeners.push(changed);
    }

    /** Moves the files to the place in the page. Returns whether the UI takes them there. */
    public Move(place: IPoint): boolean {
        return this.Tell({ Kind: "Over", Place: place });
    }

    /** Takes the files off the page. */
    public Leave(): void {
        this.Tell({ Kind: "Left" });
    }

    /** Drops what lies at the paths on the place in the page. Returns whether the UI takes it. */
    public Drop(place: IPoint, paths: readonly string[]): boolean {
        return this.Tell({ Kind: "Dropped", Place: place, Files: paths.map(this._fileAt) });
    }

    /** Tells each listener the step. Returns whether one of them takes the files. */
    private Tell(drag: FileDrag): boolean {
        return this._listeners.map(listener => listener(drag)).includes(true);
    }
}