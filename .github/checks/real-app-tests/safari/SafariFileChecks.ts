import Assert from "node:assert/strict";
import { BoxOf, DropFrom } from "../checks/DroppedFile.ts";
import { GameVersion, LoadedStatus, WaitForFiles, WaitForStatus } from "../checks/PageSteps.ts";
import type { IPageProbe } from "../driver/IPageProbe.ts";
import { ChordSteps } from "../driver/TypedText.ts";
import { GameFileNames } from "../driver/UserData.ts";
import type { ISafariCheck } from "./ISafariCheck.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** The checks of the files of the game in Safari: the drop, the dialog and .NET. */
export const SafariFileChecks: readonly ISafariCheck[] = [
    {
        Name: "Files dropped from another program load, and the browser keeps the icons of the archive",

        /** Drops both files. */
        async Run(stage) {
            const { App: app, Source: source } = stage;
            await stage.Open();
            await DropFrom(source, app, stage.GameFile("Mappings"), BoxOf("Mappings"), "Mappings");
            await WaitForFiles(app, "", GameFileNames.Mappings);
            await DropFrom(source, app, stage.GameFile("Archive"), BoxOf("Archive"), "Archive");
            await WaitForFiles(app, GameFileNames.Archive, GameFileNames.Mappings);
            await WaitForStatus(app, `${LoadedStatus}${GameVersion}.`);
            const iconCount = await app.System.Evaluate(`return await new Promise((resolve, reject) => {
                const opening = indexedDB.open("Palworld-Randomizer-Icons");
                opening.onerror = reject;
                opening.onsuccess = () => {
                    const count = opening.result.transaction("Images").objectStore("Images").count();
                    count.onsuccess = () => { resolve(String(count.result)); };
                };
            });`);
            Assert.ok(Number(iconCount) > 0, "the browser keeps no icon of the archive");
        },
    },
    {
        Name: "The dialog for the archive offers no other file, and a reload forgets the chosen file",

        /** Moves from the archive in the dialog to the mapping file beside it, which the dialog must skip. */
        async Run(stage) {
            const { App: app, Browser: browser } = stage;
            await stage.Open();
            await browser.WatchDialog(true);
            await app.Click("[data-game-file=Archive] button");
            await app.Window("the dialog", () => browser.Dialog !== null);
            await stage.Repeat("the box for a path", () => app.Input(...ChordSteps(["Command", "Shift"], "g")),
                () => browser.Dialog?.HasPathBox === true);
            await app.Type(stage.GameFile("Archive"));
            await app.Keys("Enter");
            await app.Window("the archive in the dialog", () => browser.Dialog?.File === GameFileNames.Archive
                && browser.Dialog.IsReady);
            // The mapping file stands above the archive. A path in the box is no test, because macOS takes every file
            // from there.
            await app.Keys("Up");
            await stage.Repeat("no dialog", () => app.Keys("Enter"), () => browser.Dialog === null);
            await browser.WatchDialog(false);
            await WaitForFiles(app, GameFileNames.Archive, "");
            await stage.Load(() => app.Shortcut("r"));
            Assert.deepEqual(await app.Page(() => probe.FileBoxes()), ["", ""], "the boxes after a reload");
        },
    },
];