import { IconFiles } from "../Tauri/IconFiles.ts";
import { DrawIcons } from "./DrawIcons.tsx";

/** Draws the icons of the names from the data folder of the desktop app. */
export function DrawDesktopIcons(names: readonly string[]): ReturnType<typeof DrawIcons> {
    return DrawIcons(new IconFiles(), names);
}