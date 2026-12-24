/** The id of the element of the plus. */
export const PlusElementId = "new-tab";

/** The id of the element of the tab with the number, by which the tab names the page area. */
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