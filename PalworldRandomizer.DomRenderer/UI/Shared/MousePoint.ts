/** A point of the window, as an event of the mouse takes it. */
export type MousePoint = Readonly<Pick<MouseEventInit, "clientX" | "clientY">>;