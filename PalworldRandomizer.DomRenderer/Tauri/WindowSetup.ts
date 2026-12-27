import type { Window as TauriWindow } from "@tauri-apps/api/window";
import { PageTexts } from "../UI/Languages/PageTexts.ts";
import { IsMac, IsWindows } from "../UI/Shared/System.ts";
import { SetEditMenu } from "./EditMenu.ts";

/**
 * Gives the app on macOS its menu and the window on Windows the edges that resize it. Tauri lays those over a web view
 * that opened later than its window only when it is told that the window is resizable.
 */
export async function SetUpWindow(window: TauriWindow): Promise<void> {
    if (IsMac()) {
        await SetEditMenu(PageTexts());
    }

    if (IsWindows()) {
        await window.setResizable(true);
    }
}