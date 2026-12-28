import { IconStore } from "../Browser/IconStore.ts";
import { DrawIcons } from "./DrawIcons.tsx";

/** Draws the icons of the names from the database of the browser. */
export function DrawBrowserIcons(names: readonly string[]): ReturnType<typeof DrawIcons> {
    return DrawIcons(new IconStore(window, reportError), names);
}