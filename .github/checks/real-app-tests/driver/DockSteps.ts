import type { App } from "./App.ts";
import type { IPageProbe } from "./IPageProbe.ts";
import { ClickNewTab, TabSpot } from "./TabSteps.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** How far from the left edge of the window a tab docks on that side. */
const _edge = 40;

/** The place of the dragged tab in the strip, counted from the end. */
const _draggedTab = -2;

/** Types the word into the search box of the new tab. */
async function TypeWord(app: App, word: string): Promise<void> {
    await app.Type(word);
    await app.Until("the word in the search box", typed => probe.Pages().endsWith(`tab*; ${typed}*`), word);
}

/**
 * Drags the tab beside a new one to the left edge, where it docks, and back into the middle. The New Tab page in front
 * has the keys before. Each release follows the last move at once, of which a web view may tell the page nothing.
 */
export async function DockAndBringBack(app: App): Promise<void> {
    await TypeWord(app, "one");
    await ClickNewTab(app);
    await TypeWord(app, "two");
    const { Left: left, Top: top, Width: width, Height: height } = app.System.State;
    const middle = Math.round(top + height / 2);
    await app.Press(await TabSpot(app, _draggedTab));
    await app.Input({ Move: [Math.round(left + _edge), middle] }, { Up: 1 });
    await app.Until("the first page docked on the left", () => /; one\*? \| two$/.test(probe.Pages()));
    await app.Press(await TabSpot(app, _draggedTab));
    await app.Input({ Move: [Math.round(left + width / 2), middle] }, { Up: 1 });
    await app.Until("the first page back in the middle", () => /; one\*?$/.test(probe.Pages()));
}