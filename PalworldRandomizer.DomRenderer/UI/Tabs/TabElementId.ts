/** The selector of the list of the tabs in the strip. */
export const StripSelector = "[role=tablist]";

/** The selector of a tab in the strip. */
export const TabSelector = "[role=tab]";

/** The id of the element of the plus. */
export const PlusElementId = "new-tab";

/** The id of the element of the tab with the number, which names the panel of its page. */
export function TabElementId(id: number): string {
    return `tab-${String(id)}`;
}

/** The id of the element of the X of the tab with the number. */
export function CloseElementId(id: number): string {
    return `close-tab-${String(id)}`;
}

/** The id of the element of the Undo item in the place of the closed tab with the number. */
export function UndoElementId(id: number): string {
    return `undo-tab-${String(id)}`;
}