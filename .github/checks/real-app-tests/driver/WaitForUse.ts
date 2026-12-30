import type { App } from "./App.ts";
import { Limits } from "./Limits.ts";

/**
 * Waits until the user can use the app: its window is in front, the page fills the window and has the keys. Input that
 * comes before goes to another window or gets lost.
 */
export async function WaitForUse(app: App): Promise<void> {
    await app.Window("the window in front with the page over the splash",
        state => state.IsVisible && state.IsActive && state.IsPageInPlace, Limits.Load);
    await app.UntilFor(Limits.Load, "the page with the keys", () => document.hasFocus());
}