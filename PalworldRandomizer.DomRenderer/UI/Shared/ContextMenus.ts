/** The selector of the text boxes. */
const _textBox = "input:is([type=text], [type=search]), textarea";

/**
 * Cancels the context menu of the web view, which no window of an app has, except in a text box, where it holds Cut,
 * Copy and Paste.
 */
export function CancelContextMenus(document: Document): void {
    document.addEventListener("contextmenu", event => {
        if (!(event.target instanceof Element && event.target.matches(_textBox))) {
            event.preventDefault();
        }
    });
}