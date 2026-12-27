import type { FileDrag } from "../UI/Host/FileDrag.js";
import { PointOf } from "../UI/Shared/IPoint.ts";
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
 * Hands each step of a drag that holds files to changed. Where changed takes the files, the pointer shows a copy, and
 * the listeners of the page that cancel other drops see that this one is taken.
 */
export function WatchFileDrags(page: Document, changed: (drag: FileDrag) => boolean): void {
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
    Listen("dragover", (event, data) => {
        if (changed({ Kind: "Over", Place: PointOf(event) })) {
            event.preventDefault();
            data.dropEffect = "copy";
        }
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