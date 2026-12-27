import type { TestContext } from "node:test";

/** Adds a text box to the page, as a page of the app has one, which gets the focus. The end of the test removes it. */
export function FocusedBox(context: TestContext): HTMLElement {
    const box = document.createElement("input");
    document.body.append(box);
    box.focus();
    context.after(() => {
        box.remove();
    });
    return box;
}

/** Whether the element, and no other one, has the focus. */
export function HasFocus(element: Element | undefined): boolean {
    return document.activeElement === element;
}