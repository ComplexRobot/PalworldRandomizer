import { emit } from "@tauri-apps/api/event";
import { CanDo, type Deed } from "../Deed.ts";
import type { IQuestionStart } from "../IQuestionStart.ts";
import type { IDriverLink } from "./IDriverLink.ts";
import type { IHand } from "./IHand.ts";

/** The place of the pointer during a drag over the desktop app. */
const _place = { Left: 200, Top: 200 } as const;

/** What Tauri tells about a drag at the place, with the paths of the files, or null for a move. */
function DragAt(paths: readonly string[] | null): unknown {
    const position = Object.fromEntries([["x", _place.Left], ["y", _place.Top]]);
    return Object.fromEntries([...paths === null ? [] : [["paths", paths] as const], ["position", position] as const]);
}

/** Whether the value is a list of texts. */
function IsTextList(value: unknown): value is readonly string[] {
    return Array.isArray(value) && value.every(item => typeof item === "string");
}

/**
 * Does the deeds around a real host. The driver does most of them. A drag over the desktop app begins in the page, at
 * the event with which Tauri tells it, because only the hand of a user begins one in the system.
 */
export class RealHand implements IHand {
    /** The start of the path of each file. */
    public readonly Folder: string;

    /** Where the host runs. */
    private readonly _system: IQuestionStart["System"];

    /** Hands the deeds to the driver. */
    private readonly _link: IDriverLink;

    /** Takes what the driver told at the start, and the link to it. */
    public constructor(start: IQuestionStart, link: IDriverLink) {
        this.Folder = start.Folder;
        this._system = start.System;
        this._link = link;
    }

    /** Does the deed, if that is possible on the system. */
    public async Do(deed: Deed): Promise<boolean> {
        if (!CanDo(this._system, deed)) {
            return false;
        }

        if (this.Folder !== "" && (deed.Kind === "Drag" || deed.Kind === "Drop" || deed.Kind === "Leave")) {
            await this.DragOverApp(deed);
        } else {
            await this._link.Send({ Kind: "Do", Deed: deed });
        }

        return true;
    }

    /** The entries that the error log got since the app started. */
    public async ReadLog(): Promise<readonly string[]> {
        const entries = await this._link.Send({ Kind: "ReadLog" });

        if (!IsTextList(entries)) {
            throw new TypeError(`The driver gave no entries of the error log: ${JSON.stringify(entries)}.`);
        }

        return entries;
    }

    /** Emits the events of Tauri for the step of the drag. On Linux, the page gets the moves from the web view too. */
    private async DragOverApp(deed: Extract<Deed, { readonly Kind: "Drag" | "Drop" | "Leave" }>): Promise<void> {
        if (deed.Kind === "Leave") {
            await emit("tauri://drag-leave");
            return;
        }

        const paths = deed.Files.map(name => `${this.Folder}${name}`);
        await emit("tauri://drag-enter", DragAt(paths));
        await emit("tauri://drag-over", DragAt(null));
        // The events of the host come in turns of their own, and the move must come after the one before it.
        await new Promise(resolve => {
            setTimeout(resolve);
        });
        document.body.dispatchEvent(new DragEvent("dragover",
            { bubbles: true, cancelable: true, clientX: _place.Left, clientY: _place.Top }));

        if (deed.Kind === "Drop") {
            await emit("tauri://drag-drop", DragAt(paths));
        }
    }
}