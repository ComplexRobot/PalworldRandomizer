import type { App } from "../driver/App.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import type { ISystem } from "../driver/ISystem.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** How far from the left edge of the page the mouse releases a tab, which then docks on that side. */
const _releaseDepth = 40;

/** Opens a tab with the button of the strip, because Safari keeps the keys, and waits until its search box has them. */
export async function ClickNewTab(app: App<ISystem>): Promise<void> {
    const count = await app.Page(() => probe.All("[role=tab]").length);
    await app.Click(".strip-button[data-next]");
    await app.Until("a new tab with the keys", (before: number) => probe.All("[role=tab]").length === before + 1
        && probe.Pages().endsWith("tab*; *"), count);
}

/** Types the word into the search box of the new tab. */
async function TypeWord(app: App<ISystem>, word: string): Promise<void> {
    await app.Type(word);
    await app.Until("the word in the search box", (typed: string) => probe.Pages().endsWith(`tab*; ${typed}*`), word);
}

/**
 * Opens two tabs, drags the first of them to the left edge, where it docks, and back into the middle. Each release
 * follows the last move at once, of which Safari may tell the page nothing.
 */
export async function DockAndBringBack(app: App<ISystem>): Promise<void> {
    const place = await app.Page(() => probe.All("[role=tab]").length);
    await ClickNewTab(app);
    await TypeWord(app, "one");
    await ClickNewTab(app);
    await TypeWord(app, "two");
    const { Left: left, Top: top, Width: width, Height: height } = app.System.State;
    const middle = Math.round(top + height / 2);
    await app.Press(await app.SpotAt("[role=tab]", place));
    await app.Input({ Move: [Math.round(left + _releaseDepth), middle] }, { Up: 1 });
    await app.Until("the first page docked on the left", () => /; one\*? \| two$/u.test(probe.Pages()));
    await app.Press(await app.SpotAt("[role=tab]", place));
    await app.Input({ Move: [Math.round(left + width / 2), middle] }, { Up: 1 });
    await app.Until("the first page back in the middle", () => /; one\*?$/u.test(probe.Pages()));
}