import type { DragListener } from "../UI/Host/DragListener.js";
import type { IFileDrags } from "../UI/Host/IFileDrags.js";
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

/** What differs between the systems in how a drag reaches the page. */
interface IDragSource {
    /** The paths of the files among those that Tauri tells. */
    FilesAmong(told: readonly string[]): readonly string[];

    /** The place in the pixels of the page that Tauri tells, or null where the page itself gets the moves. */
    PlaceOf(told: IToldPlace): IPoint | null;

    /** Hands over each move that the page itself gets from now on, if it gets any. */
    WatchMoves(take: (move: DragEvent) => void): void;
}

/** What the path of a file starts with on Linux, where Tauri hands over the address of a link as if it were one. */
const _root = "/";

/**
 * The drags on Linux. WebKitGTK lets the page follow the pointer too, and refuses a drop unless the page takes it, so
 * the moves come from the page.
 */
function LinuxSource(): IDragSource {
    return {
        FilesAmong: told => told.filter(path => path.startsWith(_root)),
        PlaceOf: () => null,

        /** Listens before the other listeners of the page. */
        WatchMoves(take) {
            document.addEventListener("dragover", take, { capture: true });
        },
    };
}

/**
 * The drags on Windows and macOS, where Tauri tells every step. It tells the place in the pixels of the screen on
 * Windows, where the ratio of the page holds the scale of the screen, the text size of the system and the scale of the
 * page. On macOS, Tauri tells it in points, of which a page that is not scaled has as many as pixels.
 */
function ToldSource(pageScale: () => number): IDragSource {
    return {
        FilesAmong: told => told,

        /** Divides the place by the scale. */
        PlaceOf(told) {
            const scale = IsWindows() ? devicePixelRatio : pageScale();
            return { Left: told.x / scale, Top: told.y / scale };
        },
        WatchMoves: () => undefined,
    };
}

/**
 * The files that the user drags over the page and drops on it. Tauri alone knows their paths, so it handles each drop
 * itself, and the page gets no event of one. On Windows and macOS, that also keeps a dragged text from the page.
 */
export class FileDrags implements IFileDrags {
    /** The web view with the page. */
    private readonly _webView: IDropView;

    /** How a drag reaches the page on this system. */
    private readonly _source: IDragSource;

    /** Takes each error of the web view. */
    private readonly _logError: (error: unknown) => void;

    /** Whether the present drag holds a file. */
    private _holdsFile = false;

    /** Where the pointer was last during the present drag. */
    private _place: IPoint = { Left: 0, Top: 0 };

    /** Takes the web view, what tells the scale that the user gave its page, and what takes its errors. */
    public constructor(webView: IDropView, pageScale: () => number, logError: (error: unknown) => void) {
        this._webView = webView;
        this._source = IsLinux() ? LinuxSource() : ToldSource(pageScale);
        this._logError = logError;
    }

    /** Hands the listener each step of a drag of files from now on. */
    public Watch(changed: DragListener): void {
        this._webView.onDragDropEvent(({ payload }) => {
            this.Take(payload, changed);
        }).catch(this._logError);
        this._source.WatchMoves(move => {
            this.TakeMove(move, changed);
        });
    }

    /** Hands the listener the step, if the drag holds a file. */
    private Take(step: IDragMessage["payload"], changed: DragListener): void {
        if (step.type === "enter") {
            this._holdsFile = this._source.FilesAmong(step.paths).length > 0;
        }

        if (!this._holdsFile) {
            return;
        }

        if (step.type === "leave") {
            this._holdsFile = false;
            changed({ Kind: "Left" });
            return;
        }

        const told = this._source.PlaceOf(step.position);
        this._place = told ?? this._place;

        if (step.type === "drop") {
            this._holdsFile = false;
            const files = this._source.FilesAmong(step.paths).map(path => new GamePath(path));
            changed({ Kind: "Dropped", Place: this._place, Files: files });
        } else if (told !== null) {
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
}