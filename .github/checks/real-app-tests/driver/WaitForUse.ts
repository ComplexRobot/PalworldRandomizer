import type { App } from "./App.ts";
import type { IPageProbe } from "./IPageProbe.ts";
import { Limits } from "./Limits.ts";
import type { RunningApp } from "./RunningApp.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/**
 * Waits until the user can use the app: its window is in front, the page fills the window and has the keys. Input that
 * comes before goes to another window or gets lost. Once more after the page shows, the app gives it the keys, which
 * takes them away for a moment. That is over when the .NET program of the app answered as often as the count says.
 */
export async function WaitForUse(app: App, running: RunningApp, answerCount = 1): Promise<void> {
    await running.Phase("AppAnswered", answerCount);
    await app.Window("the window in front with the page over the splash",
        state => state.IsVisible && state.IsActive && state.IsPageInPlace, Limits.Load);
    await app.UntilFor(Limits.Load, "the page with the keys", () => probe.KeepsKeys);
}