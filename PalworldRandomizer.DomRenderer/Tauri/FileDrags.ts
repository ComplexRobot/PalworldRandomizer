import type { FileDrag } from "../UI/Host/FileDrag.js";
import { type IPoint, PointOf } from "../UI/Shared/IPoint.ts";
import { IsLinux, IsWindows } from "../UI/Shared/System.ts";
import { GamePath } from "./GamePath.ts";

/** A place in the web view, in the pixels that Tauri takes from the system. */
declare interface IToldPlace {
    /** The distance from the left side. */
    readonly x: number;

    /** The distance from the top. */
    readonly y: number;
}

/** A step of a drag that names what the user drags: its start over the web view, or its drop. */
declare interface IFilesStep {
    /** The step. */
    readonly type: "enter" | "drop";

    /** The path of each file, and on Linux also the address of each link. */
    readonly paths: readonly string[];

    /** The place of the pointer. */
    readonly position: IToldPlace;
}

/** A move of the pointer during a drag. */
declare interface IMoveStep {
    /** The step. */
    readonly type: "over";

    /** The place of the pointer. */
    readonly position: IToldPlace;
}

/** The end of a drag that dropped nothing on the web view. */
declare interface ILeaveStep {
    /** The step. */
    readonly type: "leave";
}

/** A message of Tauri about a drag. */
declare interface IDragMessage {
    /** The step of the drag. */
    readonly payload: IFilesStep | IMoveStep | ILeaveStep;
}

/** What tells of the drags: Tauri's web view. Tauri's own declaration loses the types of a listener. */
declare interface IDropView {
    /** Calls the listener at each step of a drag, until the function in the answer is called. */
    onDragDropEvent(listener: (message: IDragMessage) => void): Promise<() => void>;
}

/** Takes each step of a drag of files, and returns whether a drop would do something at its place. */
type DragListener = (drag: FileDrag) => boolean;

/** What the path of a file starts with on Linux, where Tauri hands over the address of a link as if it were one. */
const _root = "/";

/** The paths of the files among those that Tauri tells. */
function FilePaths(told: readonly string[]): readonly string[] {
    return IsLinux() ? told.filter(path => path.startsWith(_root)) : told;
}

/**
 * The files that the user drags over the page and drops on it. Tauri alone knows their paths, so it handles each drop
 * itself, and the page gets no event of one. On Windows and macOS, that also keeps a dragged text from the page.
 */
export class FileDrags {
    /** The web view with the page. */
    private readonly _webView: IDropView;

    /** Tells the scale that the user gave the page. */
    private readonly _pageScale: () => number;

    /** Takes each error of the web view. */
    private readonly _fail: (error: unknown) => void;

    /** Whether the present drag holds a file. */
    private _holdsFile = false;

    /** Where the pointer was last during the present drag. */
    private _place: IPoint = { Left: 0, Top: 0 };

    /** Takes the web view, the scale of its page and what takes its errors. */
    public constructor(webView: IDropView, pageScale: () => number, fail: (error: unknown) => void) {
        this._webView = webView;
        this._pageScale = pageScale;
        this._fail = fail;
    }

    /**
     * Hands the listener each step of a drag of files from now on. WebKitGTK lets the page follow the pointer too, and
     * refuses a drop unless the page takes it, so on Linux the moves come from the page.
     */
    public Watch(changed: DragListener): void {
        this._webView.onDragDropEvent(({ payload }) => {
            this.Take(payload, changed);
        }).catch(this._fail);

        if (IsLinux()) {
            document.addEventListener("dragover", move => {
                this.TakeMove(move, changed);
            }, { capture: true });
        }
    }

    /** Hands the listener the step, if the drag holds a file. */
    private Take(step: IDragMessage["payload"], changed: DragListener): void {
        if (step.type === "enter") {
            this._holdsFile = FilePaths(step.paths).length > 0;
        }

        if (!this._holdsFile) {
            return;
        }

        if (step.type === "leave") {
            this._holdsFile = false;
            changed({ Kind: "Left" });
            return;
        }

        if (!IsLinux()) {
            this._place = this.PlaceOf(step.position);
        }

        if (step.type === "drop") {
            this._holdsFile = false;
            const files = FilePaths(step.paths).map(path => new GamePath(path));
            changed({ Kind: "Dropped", Place: this._place, Files: files });
        } else if (!IsLinux()) {
            changed({ Kind: "Over", Place: this._place });
        }
    }

    /**
     * Hands the listener the place of the move over the page, if the drag holds a file. Takes the drop there when the
     * listener does, before the page refuses it.
     */
    private TakeMove(move: DragEvent, changed: DragListener): void {
        this._place = PointOf(move);

        if (this._holdsFile && changed({ Kind: "Over", Place: this._place })) {
            move.preventDefault();

            if (move.dataTransfer !== null) {
                move.dataTransfer.dropEffect = "copy";
            }
        }
    }

    /**
     * The place in the pixels of the page. Tauri tells it in the pixels of the screen on Windows, where the ratio of
     * the page holds the scale of the screen, the text size of the system and the scale of the page. On macOS, Tauri
     * tells it in points, of which a page that is not scaled has as many as pixels.
     */
    private PlaceOf(told: IToldPlace): IPoint {
        const scale = IsWindows() ? devicePixelRatio : this._pageScale();
        return { Left: told.x / scale, Top: told.y / scale };
    }
}