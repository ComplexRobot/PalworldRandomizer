/** The sides of an area in the window, in pixels from the top left corner of the window. */
export type Area = Readonly<Pick<DOMRect, "left" | "top" | "right" | "bottom">>;