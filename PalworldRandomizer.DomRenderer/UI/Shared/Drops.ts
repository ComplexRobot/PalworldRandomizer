/**
 * The types of which a drag lists at least one when it holds more than a text: a file, or the address of a file, a
 * picture or a link. WebKitGTK lists a file by its address alone.
 */
const _addressTypes: readonly string[] = ["Files", "text/uri-list"];

/** The selector of the elements whose text the user edits. */
const _editedText = ":read-write";

/** Whether the pointer drags a mere text over a text box, to which the browser adds it. */
function AddsText(event: DragEvent): boolean {
    return event.target instanceof Element && event.target.matches(_editedText)
        && event.dataTransfer?.types.some(type => _addressTypes.includes(type)) === false;
}

/**
 * Cancels what the browser does itself with a file, a picture, a link or a text that the user drops on the page, which
 * can be to open it in the place of the page. A text box still takes a text. A part of the page that takes a drop
 * cancels the events dragover and drop itself, and this then leaves them alone.
 */
export function CancelDrops(document: Document): void {
    (["dragover", "drop"] as const).forEach(type => {
        document.addEventListener(type, event => {
            if (event.defaultPrevented || AddsText(event)) {
                return;
            }

            event.preventDefault();

            if (event.dataTransfer !== null) {
                event.dataTransfer.dropEffect = "none";
            }
        });
    });
}