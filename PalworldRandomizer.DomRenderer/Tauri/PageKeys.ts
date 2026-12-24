import { IsWindows } from "../UI/Shared/System.ts";

/** What gives the page the keys: Tauri's web view. */
declare interface IFocusedWebView {
    /** Gives the web view the keys. */
    setFocus(): Promise<void>;
}

/** What tells whether the user minimized the window: Tauri's window. */
declare interface IMinimizedWindow {
    /** Whether the window is minimized. */
    isMinimized(): Promise<boolean>;
}

/**
 * Gives the page the keys, except while its window is minimized on Windows. The web view refuses them then, which Tauri
 * would write to the error log.
 */
export async function GiveKeys(webView: IFocusedWebView, frame: IMinimizedWindow): Promise<void> {
    if (!IsWindows() || !await frame.isMinimized()) {
        await webView.setFocus();
    }
}

/**
 * Gives the page the keys after the next change of its size if it lacks them then, and so on until it has them. So the
 * page of a minimized window on Windows gets them, because its size changes when the user restores the window. Hands
 * fail each error.
 */
export function AskForKeys(webView: IFocusedWebView, frame: IMinimizedWindow, fail: (error: unknown) => void): void {
    window.addEventListener("resize", () => {
        if (!document.hasFocus()) {
            AskForKeys(webView, frame, fail);
            GiveKeys(webView, frame).catch(fail);
        }
    }, { once: true });
}