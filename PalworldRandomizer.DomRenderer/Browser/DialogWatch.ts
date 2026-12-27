/** The least width of a window, in CSS pixels, over which Chromium 157 to 159 open a dialog for files. */
const _leastWidth = 400;

/** The least height of such a window. */
const _leastHeight = 300;

/** The parts of the window of a page that tell whether a dialog opens over it. */
type DialogPage =
    Pick<Window, "addEventListener" | "removeEventListener" | "document" | "outerHeight" | "outerWidth">;

/**
 * Watches from now on whether a dialog for files opens over the page. Returns a function that ends the watch and gives
 * whether Chromium refused the dialog because of its small window. Chromium 157 to 159 do so on a computer, and the
 * page gets the same answer as from a dialog that the user closes. But only a dialog that opens takes the focus from
 * the page, and on a phone it hides the page.
 */
export function WatchDialog(page: DialogPage): () => boolean {
    let hasOpened = false;

    /** Notes that a dialog has opened. */
    function NoteDialog(): void {
        hasOpened = true;
    }

    page.addEventListener("blur", NoteDialog);
    page.document.addEventListener("visibilitychange", NoteDialog);
    return () => {
        page.removeEventListener("blur", NoteDialog);
        page.document.removeEventListener("visibilitychange", NoteDialog);
        return !hasOpened && (page.outerWidth < _leastWidth || page.outerHeight < _leastHeight);
    };
}