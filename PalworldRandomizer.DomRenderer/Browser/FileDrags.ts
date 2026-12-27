import type { FileDrag } from "../UI/Host/FileDrag.js";
import { IsFirefox } from "../UI/Shared/Browser.ts";
import { PointOf } from "../UI/Shared/IPoint.ts";
import { IsLinux } from "../UI/Shared/System.ts";
import { BrowserFile } from "./BrowserFile.ts";
import { IsFileHandle } from "./IsFileHandle.ts";

/** The type that each drag lists that holds a file. */
const _fileType = "Files";

/**
 * The dropped file with its handle, or null where the browser gives none that the page can read. In some versions of
 * Chromium, the handle of a file in a folder like Program Files claims to be readable and is not.
 */
async function RememberedFile(item: DataTransferItem): Promise<BrowserFile | null> {
    try {
        const handle = await item.getAsFileSystemHandle?.();

        if (!IsFileHandle(handle)) {
            return null;
        }

        const file = new BrowserFile(handle.name, handle);
        return await file.Check() === null ? file : null;
    } catch (error: unknown) {
        if (error instanceof DOMException) {
            return null;
        }

        throw error;
    }
}

/**
 * The dropped file or folder, or null for anything else. The browser gives what the item holds only during the event of
 * the drop, so this asks for everything before it waits.
 */
async function DroppedFile(item: DataTransferItem): Promise<BrowserFile | null> {
    const entry = item.webkitGetAsEntry();
    const file = item.getAsFile();

    if (entry?.isDirectory === true) {
        return new BrowserFile(entry.name, null);
    }

    return await RememberedFile(item) ?? (file && new BrowserFile(file.name, file));
}

/** The dropped files and folders in their order. */
async function DroppedFiles(items: DataTransferItemList): Promise<readonly BrowserFile[]> {
    const files = await Promise.all(Array.from(items, DroppedFile));
    return files.filter(file => file !== null);
}

/**
 * What the pointer shows where changed takes no files. Chromium on Linux tells the program with the files at each move
 * what the page answered to the move before. That program drops nothing after a refusal, so a jump of the pointer onto
 * a box would lose the files. There the page refuses none, and a drop beside the boxes does nothing.
 */
function EffectBesideBoxes(): "copy" | "none" {
    return IsLinux() && !IsFirefox() ? "copy" : "none";
}

/**
 * Hands each step of a drag that holds files to changed, and answers the browser itself, so that it never opens or
 * downloads the files. Where changed takes the files, the pointer shows a copy.
 */
export function WatchFileDrags(page: Document, changed: (drag: FileDrag) => boolean): void {
    const effectBeside = EffectBesideBoxes();
    let entered: EventTarget | null = null;

    /** Has react answer each event of the type whose drag holds files, before the other listeners of the page. */
    function Listen(type: "dragenter" | "dragover" | "dragleave" | "drop",
        react: (event: DragEvent, data: DataTransfer) => void): void {
        page.addEventListener(type, event => {
            if (event.dataTransfer?.types.includes(_fileType) === true) {
                react(event, event.dataTransfer);
            }
        }, { capture: true });
    }

    Listen("dragenter", event => {
        entered = event.target;
    });
    // Chromium sends dragenter alone for the first move onto an element. The answer to it decides about a drop there.
    (["dragenter", "dragover"] as const).forEach(type => {
        Listen(type, (event, data) => {
            event.preventDefault();
            data.dropEffect = changed({ Kind: "Over", Place: PointOf(event) }) ? "copy" : effectBeside;
        });
    });
    // A drag enters the next element before it leaves the last one, so it leaves the page from the last one entered.
    Listen("dragleave", event => {
        if (event.target === entered) {
            changed({ Kind: "Left" });
        }
    });
    Listen("drop", (event, data) => {
        const place = PointOf(event);
        event.preventDefault();
        DroppedFiles(data.items).then(files => {
            changed({ Kind: "Dropped", Place: place, Files: files });
        }).catch(reportError);
    });
}