import type { Area } from "./Area.ts";

/** The area of the window, in which its own top left corner is the start. */
export function WindowArea(): Area {
    return { left: 0, top: 0, right: window.innerWidth, bottom: window.innerHeight };
}