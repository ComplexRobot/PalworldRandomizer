/**
 * What tells the events of the pointer that drags in the tests from those of others. It has the number that user-event
 * gives the mouse, and jsdom lets an element capture it.
 */
export const TestPointer: Readonly<Pick<PointerEventInit, "pointerId" | "isPrimary">> =
    { pointerId: 1, isPrimary: true };