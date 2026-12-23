import { LogicalSize } from "@tauri-apps/api/dpi";
import type { Window as TauriWindow } from "@tauri-apps/api/window";
import { IsMac, IsWindows } from "../UI/Shared/System.ts";
import { SetEditMenu } from "./EditMenu.ts";

/** The least width of the window, in pixels of the page. */
const _leastWidth = 480;

/** The least height of the window, in pixels of the page. */
const _leastHeight = 360;

/**
 * Gives the window its least size, on macOS the shadow and the menu of the app that it lacks without them, and on
 * Windows the edges that resize it. Tauri lays those over a web view that opened later than its window only when it is
 * told that the window is resizable.
 */
export async function SetUpWindow(window: TauriWindow): Promise<void> {
    await window.setMinSize(new LogicalSize(_leastWidth, _leastHeight));

    if (IsMac()) {
        await window.setShadow(true);
        await SetEditMenu();
    }

    if (IsWindows()) {
        await window.setResizable(true);
    }
}