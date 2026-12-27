import { EndingOf } from "../UI/GameFiles/GameFileNames.ts";
import type { GameFileName } from "../UI/Host/GameFileName.js";
import { AskTwice } from "./AskTwice.ts";
import type { FilePicker } from "./FilePicker.js";

/** The type of the contents of a file whose ending no system knows. */
const _unknownContents = "application/octet-stream";

/** The name of the error of a dialog that the browser does not let the page open. */
const _refusal = "NotAllowedError";

/** The name of the error of a dialog that ends without a file. */
const _closing = "AbortError";

/** Whether the error has the name and comes from the browser. */
function HasName(error: unknown, name: string): boolean {
    return error instanceof DOMException && error.name === name;
}

/**
 * Whether the error is that of a dialog that the browser does not let the page open. The settings of the browser can
 * forbid a page the files that the browser remembers, and the browser refuses such a dialog while another one is open.
 */
export function IsRefusal(error: unknown): boolean {
    return HasName(error, _refusal);
}

/**
 * Opens the dialog whose files the browser can remember, for files with the ending of the game file, whose type the
 * dialog calls typeName. Gives the handle of the chosen file. Gives null when the user cancels, when the browser
 * refuses the folder and when its window is too small for a dialog, which look alike to the page. Fails with an error
 * that IsRefusal knows when the browser does not let the page open the dialog.
 */
export async function PickFile(pick: FilePicker, name: GameFileName,
    typeName: string): Promise<FileSystemFileHandle | null> {
    try {
        const [handle] = await AskTwice(() => pick({
            types: [{ description: typeName, accept: { [_unknownContents]: [EndingOf(name)] } }],
        }), _refusal);
        return handle ?? null;
    } catch (error: unknown) {
        if (HasName(error, _closing)) {
            return null;
        }

        throw error;
    }
}

/**
 * Opens the ordinary dialog of the browser, for files with the ending or for all files without one. Gives the chosen
 * file, or null when the user cancels.
 */
export function ChooseFile(page: Document, ending: string | null): Promise<File | null> {
    const input = page.createElement("input");
    input.type = "file";
    input.accept = ending ?? "";
    input.hidden = true;
    page.body.append(input);
    return new Promise(resolve => {
        ["change", "cancel"].forEach(type => {
            input.addEventListener(type, () => {
                input.remove();
                resolve(input.files?.[0] ?? null);
            });
        });
        input.click();
    });
}