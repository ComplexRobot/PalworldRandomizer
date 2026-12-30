import type { App } from "./App.ts";
import type { IPageProbe } from "./IPageProbe.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** How far above its middle a tab is pressed, because the title bar of macOS lies over the upper part of the tabs. */
const _pressShift = process.platform === "darwin" ? 6 : 0;

/** Opens a tab with the button of the strip, and waits until its search box has the keys. */
export async function ClickNewTab(app: App): Promise<void> {
    const count = await app.Page(() => probe.All("[role=tab]").length);
    await app.Click(".strip-button[data-next]");
    await app.Until("a new tab with the keys", before => probe.All("[role=tab]").length === before + 1
        && probe.Pages().endsWith("tab*; *"), count);
}

/** The point where a press takes the tab, which is counted from the left, or from the end when it is negative. */
export async function TabSpot(app: App, index: number): Promise<readonly [number, number]> {
    const [left, top] = app.OnScreen(await app.Until("a free tab", place => {
        const tab = probe.All("[role=tab]").at(place);
        return tab === undefined ? null : probe.SpotOf(tab);
    }, index));
    return [left, top - _pressShift];
}