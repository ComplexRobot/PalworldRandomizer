import { LogicalSize } from "@tauri-apps/api/dpi";
import type { Window as TauriWindow } from "@tauri-apps/api/window";
import { IsMac } from "../UI/Shared/System.ts";
import { SetEditMenu } from "./EditMenu.ts";
import { LeastHeight, LeastWidth } from "./WindowDrag.ts";

/** Gives the window its least size, and on macOS the shadow and the menu of the app that it lacks without them. */
export async function SetUpWindow(window: TauriWindow): Promise<void> {
    await window.setMinSize(new LogicalSize(LeastWidth, LeastHeight));

    if (IsMac()) {
        await window.setShadow(true);
        await SetEditMenu();
    }
}