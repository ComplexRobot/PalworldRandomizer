import Assert from "node:assert/strict";
import { LockSeed, OpenRandomizer, RandomizerLabels, TypedSeed } from "../checks/RandomizerSteps.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import { ChordSteps } from "../driver/TypedText.ts";
import type { ISafariCheck } from "./ISafariCheck.ts";
import { ClickNewTab, DockAndBringBack } from "./TabSteps.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/**
 * What the app writes into its error log when a reload comes while the page still loads .NET. WebKit then ends the open
 * downloads, and the page notes that before it goes away.
 */
const _canceledDownload = " failed 0 TypeError: Load failed";

/** Waits in the page until it has drawn what it changed so far. */
const _nextFrames = `await new Promise(resolve => {
        requestAnimationFrame(() => { requestAnimationFrame(resolve); });
    });
    return "";`;

/** The checks of what Safari does with the page itself: its storage, its shortcuts and its mouse. */
export const SafariPageChecks: readonly ISafariCheck[] = [
    {
        Name: "Changed settings survive a reload, and with Auto-Restore Settings off a hard reload begins anew",
        LoggedErrors: [_canceledDownload],

        /** Changes a number and a switch, and loads the page twice. */
        async Run(stage) {
            const { App: app } = stage;
            await stage.Open();
            await ClickNewTab(app);
            await OpenRandomizer(app, "0", false);
            await LockSeed(app);
            await app.Until("the seed in its box", (label: string, seed: string) =>
                probe.Labeled(label)?.value === seed, RandomizerLabels.Seed, TypedSeed);
            await stage.Load(() => app.Shortcut("r"));
            await ClickNewTab(app);
            await OpenRandomizer(app, TypedSeed, true);
            await app.ClickLabeled(RandomizerLabels.Restore);
            await app.Until("the switch off", (label: string) => {
                const box = probe.Labeled(label);
                return box instanceof HTMLInputElement && !box.checked;
            }, RandomizerLabels.Restore);
            await stage.Load(() => app.Input(...ChordSteps(["Command", "Alt"], "r")));
            await ClickNewTab(app);
            await OpenRandomizer(app, "0", false);
        },
    },
    {
        Name: "Control+T and Control+W leave the tabs of the app, and Safari keeps Command+T and Command+W",

        /** Presses each of the keys, and compares the tabs. */
        async Run(stage) {
            const { App: app } = stage;
            await stage.Open();
            await ClickNewTab(app);
            const pages = await app.Page(() => probe.Pages());

            for (const key of ["t", "w"]) {
                await app.Input(...ChordSteps(["Control"], key));
                await app.Until(`the end of Control+${key} on the page`,
                    (name: string) => probe.Heard.some(event => event.Type === "keyup" && event.Key === name), key);
                await app.System.Evaluate(_nextFrames);
                Assert.equal(await app.Page(() => probe.Pages()), pages, `the tabs after Control+${key}`);
            }

            await app.Shortcut("t");
            await app.Until("a tab of Safari in front", () => document.visibilityState === "hidden");
            await app.Shortcut("w");
            await app.Until("the page in front again", () => document.visibilityState === "visible");
            Assert.equal(await app.Page(() => probe.Pages()), pages, "the tabs after Command+T and Command+W");
        },
    },
    {
        Name: "A tab docks and comes back when the mouse is released in the same moment as its last move",

        /** Drags the tab to the left edge and back. */
        async Run(stage) {
            await stage.Open();
            await DockAndBringBack(stage.App);
        },
    },
];