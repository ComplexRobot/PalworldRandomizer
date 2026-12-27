import { EndingOf } from "../UI/GameFiles/GameFileNames.ts";
import type { GameFileName } from "../UI/Host/GameFileName.js";
import { AskTwice } from "./AskTwice.ts";
import type { FilePicker } from "./FilePicker.js";

/** The type of the contents of a file whose ending no system knows. */
const _unknownContents = "application/octet-stream";

/** The name of the error of a dialog that the browser refuses to open, as while another one is open. */
const _refusal = "NotAllowedError";

/** The names of the errors of a dialog that gives no file, because the user or the browser closed or refused it. */
const _closings: readonly string[] = ["AbortError", _refusal];

/**
 * Opens the dialog whose files the browser can remember, for files with the ending of the game file, whose type the
 * dialog calls typeName. Gives the handle of the chosen file. Gives null when the user cancels, when the browser
 * refuses the folder, which look alike to the page, and while such a dialog is open.
 */
export async function PickFile(pick: FilePicker, name: GameFileName,
    typeName: string): Promise<FileSystemFileHandle | null> {
    try {
        const [handle] = await AskTwice(() => pick({
            types: [{ description: typeName, accept: { [_unknownContents]: [EndingOf(name)] } }],
        }), _refusal);
        return handle ?? null;
    } catch (error: unknown) {
        if (error instanceof DOMException && _closings.includes(error.name)) {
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