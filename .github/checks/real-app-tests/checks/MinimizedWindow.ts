import type { App } from "../driver/App.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import { Limits } from "../driver/Limits.ts";
import { CountAnswers, WaitForAnswers } from "./HostAnswers.ts";
import { WaitForText } from "./PageSteps.ts";
import { PlaceOf } from "./WindowMoves.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** The name of the check of the minimized window on each system. */
export const MinimizedWindowCheck = "The minimized window answers the app and comes back at its place with the keys";

/** Minimizes the window and brings it back by the acts, and requires that the page answers the host in between. */
export async function RequireAnswersWhileMinimized(app: App, minimize: () => Promise<void>,
    restore: () => Promise<void>): Promise<void> {
    await CountAnswers(app);
    const before = PlaceOf(await app.Settled());
    await minimize();
    await app.Window("the minimized window without the keys", state => state.IsMinimized && !state.IsActive);
    // The host offers a restart when a page does not answer it for 10 seconds.
    await WaitForAnswers(app, Limits.Load);
    await restore();
    await app.Window("the window back at its place", state => !state.IsMinimized && state.IsActive
        && PlaceOf(state).join() === before.join());
    await app.Until("the page with the keys", () => probe.KeepsKeys);
    await app.Type("x");
    await WaitForText(app, "x");
}